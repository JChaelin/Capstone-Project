import csv
from datetime import datetime
from pymongo import MongoClient, UpdateOne
import os

# MongoDB 연결
client = MongoClient("mongodb://localhost:27017/")
db = client["db"]
collection = db["whitelist_urls"]

# 진행 기록 파일
PROGRESS_FILE = "whitelist_progress.txt"

# 진행 위치 로딩
def load_progress():
    if os.path.exists(PROGRESS_FILE):
        with open(PROGRESS_FILE, "r") as f:
            return set(line.strip() for line in f.readlines())
    return set()

# 진행 위치 저장 (한 배치 단위로 저장)
def save_progress(processed_domains):
    try:
        with open(PROGRESS_FILE, "a") as f:
            if processed_domains:
                f.write("\n".join(processed_domains) + "\n")
            else:
                f.write("")  # 빈 파일이라도 생성
        print(f"[INFO] 진행 파일 저장됨: {len(processed_domains):,}개 기록")
    except Exception as e:
        print(f"[ERROR] 진행 파일 저장 실패: {e}")

# 도메인 정규화 (www. 제거만 적용)
def normalize_domain(raw):
    domain = raw.strip().lower()
    if domain.startswith("www.") and domain.count(".") >= 2:
        domain = domain[4:]
    return domain

# CSV 로드 및 중복 제거
def load_whitelist_domains_from_files(file_paths, already_processed):
    seen = set()
    batch = []

    for path in file_paths:
        if not os.path.exists(path):
            print(f"❌ 파일 없음: {path}")
            continue

        with open(path, "r", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            for row in reader:
                if not row or not row[0].strip():
                    continue
                domain = normalize_domain(row[0])
                if not domain or domain in seen or domain in already_processed:
                    continue
                seen.add(domain)
                batch.append(domain)

    return batch

# MongoDB batch upsert
def batch_upsert(domains, batch_size=10000):
    inserted_total = 0

    for i in range(0, len(domains), batch_size):
        batch = domains[i:i + batch_size]
        operations = [
            UpdateOne(
                {"domain": d},
                {"$set": {"domain": d, "added_date": datetime.utcnow()}},
                upsert=True
            ) for d in batch
        ]
        if operations:
            result = collection.bulk_write(operations, ordered=False)
            inserted_total += result.upserted_count
            print(f"[+] {i + len(batch):,}개 처리됨 (신규: {result.upserted_count:,})")

        # ✅ 중간 중단 복구용 → 배치 단위로 저장
        save_progress(batch)

    return inserted_total

# 실행 함수
def merge_whitelist_upsert():
    file1 = r"C:\capstone\DB\alive_domains_final_normalized_part1.csv"
    file2 = r"C:\capstone\DB\alive_domains_final_normalized_part2.csv"

    already_done = load_progress()
    print(f"[INFO] 이전에 처리한 도메인 수: {len(already_done):,}")

    domains_to_process = load_whitelist_domains_from_files([file1, file2], already_done)
    print(f"[INFO] 이번에 처리할 도메인 수: {len(domains_to_process):,}")

    inserted = batch_upsert(domains_to_process)

    print("✅ 화이트리스트 삽입 완료")
    print(f" - 신규 추가: {inserted:,}건")
    print(f" - 총 유지 중인 도메인 수: {collection.count_documents({}):,}건")

# 실행
if __name__ == "__main__":
    merge_whitelist_upsert()

