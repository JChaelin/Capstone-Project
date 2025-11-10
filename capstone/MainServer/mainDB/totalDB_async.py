import redis
import json
from ..connect_db import db
from urllib.parse import urlparse
from Shared.hash import url_hash  # URL 해시 처리 공통 함수
from Shared.normalize import normalize_url

TTL_SECONDS = 3600 * 12  # 12시간 TTL

# ✅ 블랙리스트 확인
async def is_blacklisted_url(url: str) -> bool:
    collection = db["blacklist_urls"]
    return await collection.find_one({"url": url}) is not None

# ✅ 화이트리스트 확인
async def is_whitelisted_domain(url: str) -> bool:
    domain = urlparse(url).netloc
    collection = db["whitelist_urls"]
    return await collection.find_one({"domain": domain}) is not None

# ✅ 블랙리스트 삽입
async def insert_blacklist_url(url: str, source: str):
    collection = db["blacklist_urls"]
    if await collection.find_one({"url": url}):
        return
    await collection.insert_one({"url": url, "source": source})

# ✅ 화이트리스트 삽입
async def insert_whitelist_domain(domain: str):
    collection = db["whitelist_urls"]
    if await collection.find_one({"domain": domain}):
        return
    await collection.insert_one({"domain": domain})

# ✅ 분석 결과 확인용 (옵션: 내부에서만 사용 중이면 삭제 가능)
def get_analysis_result_from_redis(url: str):
    state_redis = redis.Redis(host="redis_state", port=6379, decode_responses=True)
    url = normalize_url(url)
    key = url_hash(url)
    result = state_redis.get(f"result:{key}")
    if result:
        return {"status": "done", "result": json.loads(result)}
    elif state_redis.exists(f"lock:{key}"):
        return {"status": "analyzing"}
    else:
        return {"status": "not_found"}


