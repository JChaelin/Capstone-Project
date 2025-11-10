import os
import base64
import requests
import redis
import json
import asyncio
from dotenv import load_dotenv
from Shared.hash import url_hash
from MainServer.mainDB.totalDB_async import insert_blacklist_url

load_dotenv()

API_KEY = os.getenv("VT_API_KEY")
VT_URL = "https://www.virustotal.com/api/v3/urls"

headers = {
    "x-apikey": API_KEY
}

# Redis 상태 저장소 연결
state_redis = redis.Redis(host="redis_state", port=6379, decode_responses=True)

def check_virustotal_url(url: str) -> dict:
    encoded_url = base64.urlsafe_b64encode(url.encode()).decode().strip("=")

    try:
        response = requests.get(f"{VT_URL}/{encoded_url}", headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()

        stats = data.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
        malicious = stats.get("malicious", 0)
        suspicious = stats.get("suspicious", 0)
        blocked = malicious > 0 or suspicious > 0

        result = {
            "url": url,
            "malicious": malicious,
            "suspicious": suspicious,
            "blocked": blocked
        }

        if blocked:
            asyncio.run(insert_blacklist_url(url, "virustotal"))
            key = url_hash(url)
            # ✅ TTL 12시간 + source 제거 + JSON 문법 수정
            state_redis.setex(f"result:{key}", 3600 * 12, json.dumps({"malicious": True}))

        return result

    except Exception:
        return False
