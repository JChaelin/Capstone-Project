import requests
import zipfile
import io
import urllib.parse
import csv
from datetime import datetime
from pymongo import MongoClient

# MongoDB 연결
client = MongoClient("mongodb://localhost:27017/")
db = client["db"]
collection = db["blacklist_urls"]

# OpenPhish 수집
def load_openphish():
    url = "https://openphish.com/feed.txt"
    response = requests.get(url)
    response.raise_for_status()

    urls = set()
    data = []
    for line in response.text.strip().splitlines():
        url = line.strip()
        if not url or not url.startswith("http") or url in urls:
            continue
        urls.add(url)
        data.append({
            "url": url,
            "added_date": datetime.utcnow().isoformat()
        })
    return data

# URLHaus 수집
def load_urlhaus():
    url = "https://urlhaus.abuse.ch/downloads/csv/"
    response = requests.get(url)
    response.raise_for_status()

    data = []
    seen = set()

    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        with z.open(z.namelist()[0]) as f:
            reader = csv.reader(io.TextIOWrapper(f, encoding="utf-8"))
            for row in reader:
                if not row or row[0].startswith("#"):
                    continue
                try:
                    _, dateadded, url, url_status, *_ = row
                    if url_status.lower() != "online":
                        continue
                    if not url or not url.startswith("http") or url in seen:
                        continue
                    seen.add(url)
                    data.append({
                        "url": url,
                        "added_date": datetime.strptime(dateadded, "%Y-%m-%d %H:%M:%S").isoformat()
                    })
                except Exception:
                    continue
    return data

# PhishTank 수집
def load_phishtank():
    url = "https://raw.githubusercontent.com/ProKn1fe/phishtank-database/master/online-valid.json"
    response = requests.get(url)
    response.raise_for_status()

    data = []
    seen = set()
    for item in response.json():
        url = item.get("url")
        if not url or not url.startswith("http") or url in seen:
            continue
        seen.add(url)
        data.append({
            "url": url,
            "added_date": datetime.utcnow().isoformat()
        })
    return data

# 통합 및 업데이트
def merge_blacklists_upsert():
    openphish_data = load_openphish()
    urlhaus_data = load_urlhaus()
    phishtank_data = load_phishtank()

    combined = []
    seen_urls = set()

    for entry in openphish_data + urlhaus_data + phishtank_data:
        if entry["url"] not in seen_urls:
            seen_urls.add(entry["url"])
            combined.append(entry)

    existing_urls = set(doc["url"] for doc in collection.find({}, {"url": 1}))
    to_delete = existing_urls - seen_urls

    inserted = 0
    for doc in combined:
        result = collection.update_one(
            {"url": doc["url"]},
            {"$set": doc},
            upsert=True
        )
        if result.upserted_id:
            inserted += 1

    deleted = 0
    if to_delete:
        deleted = collection.delete_many({"url": {"$in": list(to_delete)}}).deleted_count

    print("✅ 블랙리스트 통합 완료")
    print(f" - 신규 추가: {inserted:,}건")
    print(f" - 삭제된 URL: {deleted:,}건")
    print(f" - 총 유지 중인 URL 수: {len(seen_urls):,}건")

# 실행
if __name__ == "__main__":
    merge_blacklists_upsert()