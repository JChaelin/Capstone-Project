import os
import requests
import redis
import json
import asyncio
from dotenv import load_dotenv
from Shared.hash import url_hash
from MainServer.mainDB.totalDB_async import insert_blacklist_url

# .env 파일 로드
load_dotenv()

API_KEY = os.getenv("GSB_API_KEY")
if not API_KEY:
    raise ValueError("Google Safe Browsing API 키가 설정되어 있지 않습니다.")

GSB_API_URL = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={API_KEY}"

# Redis 상태 저장소 연결
state_redis = redis.Redis(host="redis_state", port=6379, decode_responses=True)

def check_google_safe_browsing_api(url: str) -> bool:
    body = {
        "client": {
            "clientId": "your-client-id",
            "clientVersion": "1.0"
        },
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}]
        }
    }

    try:
        response = requests.post(GSB_API_URL, json=body, timeout=5)
        response.raise_for_status()
        data = response.json()

        if "matches" in data:
            asyncio.run(insert_blacklist_url(url, "gsb"))
            key = url_hash(url)
            state_redis.setex(f"result:{key}", 3600 * 12, json.dumps({"malicious": True}))
            return True

        return False

    except Exception:
        return False