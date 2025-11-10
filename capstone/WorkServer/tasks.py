from celery import Celery
import redis
import json
import asyncio
from urllib.parse import urlparse
import psutil, os, sys

from Shared.hash import url_hash
from Shared.normalize import normalize_url
from WorkServer.redis_container_pool import get_available_container, release_container
from MainServer.mainDB.totalDB_sync import insert_blacklist_url, insert_whitelist_domain
from celery.exceptions import Retry

from playwright.async_api import async_playwright
from WorkServer.DynamicAnalysis.directAnalysis.direct_analysis import run_direct_detections
from WorkServer.DynamicAnalysis.mixtureAnalysis.iframe_detector import detect_iframe_anomalies
from WorkServer.DynamicAnalysis.scoredAnalysis.result import run_combined_helper_signals

app = Celery("tasks", broker="redis://redis_queue:6379/0")
state_redis = redis.Redis(host="redis_state", port=6379, decode_responses=True)

TTL_SECONDS = 3600 * 12  # 12시간 TTL

def kill_browser_children():
    parent = psutil.Process(os.getpid())
    for child in parent.children(recursive=True):
        try:
            child.kill()
        except Exception:
            pass

async def run_playwright_analysis(url):
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        response_list = []
        page.on("response", lambda r: response_list.append(r))

        await page.goto(url, timeout=15000)

        start_mem = psutil.Process().memory_info().rss

        direct = await run_direct_detections(page, context)

        if psutil.Process().memory_info().rss - start_mem > 500_000_000:
            print("⚠️ 메모리 임계치 초과", flush=True)
            return True, "memory_over"
        elif direct["is_malicious"]:
            return True, direct.get("reason", "direct")
        else:
            combo = detect_iframe_anomalies(url)
            if combo["malicious"]:
                return True, "combo"
            else:
                scored = await run_combined_helper_signals(page, response_list, url)
                if scored["is_malicious"]:
                    return True, "score"
                else:
                    return False, None

@app.task(bind=True, max_retries=3, default_retry_delay=2)
def analyze_url_task(self, url):
    url = normalize_url(url)
    key = url_hash(url)
    state_redis.set(f"lock:{key}", 1)

    container_id = get_available_container()
    if not container_id:
        raise self.retry()

    try:
        malicious, reason = asyncio.run(run_playwright_analysis(url))

        if malicious:
            insert_blacklist_url(url, "dynamic")
        else:
            domain = urlparse(url).netloc
            insert_whitelist_domain(domain)

        result_payload = {"malicious": malicious, "reason": reason}
        state_redis.setex(f"result:{key}", TTL_SECONDS, json.dumps(result_payload))

    except Retry:
        raise

    except Exception as e:
        print(f"[!] 분석 예외: {e}", flush=True)
        result_payload = {
            "malicious": True,
            "reason": f"exception:{str(e)}"
        }
        state_redis.setex(f"result:{key}", TTL_SECONDS, json.dumps(result_payload))

    finally:
        release_container(container_id)
        state_redis.delete(f"lock:{key}")
        try:
            kill_browser_children()
        except Exception as e:
            print(f"[!] psutil 정리 실패: {e}", flush=True)

    return {"malicious": malicious if 'malicious' in locals() else None}














