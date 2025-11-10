from fastapi import APIRouter
from MainServer.mainDB.totalDB_async import is_whitelisted_domain, is_blacklisted_url
from Shared.hash import url_hash
from Shared.normalize import normalize_url
from WorkServer.tasks import analyze_url_task
import redis, json
from urllib.parse import urlparse

router = APIRouter()
state_redis = redis.Redis(host="redis_state", port=6379, decode_responses=True)
TTL = 3600 * 12

SUSPICIOUS_PATHS = set([
    "/", "/index.html", "/my-site", "/v3/signin/identifier", "/l", "/my-site-1",
    "/f/1", "/pages/responsepage.aspx", "/index.php", "/interactivelogin", "/pac/calcul.php",
    "/away.php", "/servicelogin", "/qe8xcuu1/dkjrve/7", "/search", "/lokaak", "/check/calcul.php",
    "/link.html", "/us", "/payment/d7ec58690f83/millennium", "/hzhjynxscju/", "/login",
    "/sign-in", "/url", "/sbi", "/ck/a", "/sbi/", "/my-site/", "/site4.sbisec.co.jp.html",
    "/my-site-2", "/en-us/", "/atts", "/admin/archived_user.php", "/qjsmxxoq/", "/tracking/click",
    "/tn.jsp", "/validacion/mailvalidation.html", "/afs/ads", "/inicio.html", "/us/",
    "/rakuten-solidbeautifulaire-login", "/netflix/", "/as.php", "/step/z.php", "/oacft6",
    "/app/", "/home/", "/web/depart.php", "/oacft6/", "/home",
    "/i", "/.i", "/sshd", "/Mozi.m", "/bin.sh", "/02.08.2022.exe", "/bin/support.client.exe",
    "//sshd", "/Photo.scr", "/uc", "/linux", "/////bin/support.client.exe", "/help.scr",
    "/tftp", "/svchost.exe", "/info.zip", "/arm7", "/1337/TORRENTOLD-1.exe", "/mips",
    "/AV.lnk", "/Video.scr", "/Video.lnk", "/TPBActivetor/TPB-ACTIVATOR-1.exe",
    "/update/TPB-1.exe", "/libcef.dll", "/xm.ocx", "/arm5", "/arm", "/sh4", "/Photo.lnk",
    "/AV.scr", "/ohshit.sh", "/Mozi.a", "/k360.exe", "/o", "/hiddenbin/boatnet.mips",
    "/hiddenbin/boatnet.x86", "/hiddenbin/boatnet.sh4", "/hiddenbin/boatnet.m68k",
    "/hiddenbin/boatnet.arc", "/wget.sh", "/main_x86", "/main_sh4", "/main_mips",
    "/main_arm5", "/main_ppc", "/main_m68k", "/main_arm7", "/main_x86_64", "/main_arm",
    "/main_arm6", "/main_mpsl", "/bin//support.client.exe", "/hiddenbin/boatnet.arm",
    "/hiddenbin/boatnet.arm5", "/hiddenbin/boatnet.mpsl", "/hiddenbin/boatnet.ppc",
    "/hiddenbin/boatnet.spc", "/hiddenbin/boatnet.arm7", "/hiddenbin/boatnet.arm6",
    "/ppc", "/arm6", "/x86", "/m68k", "/i686", "/c.sh", "/download/static/files/BootstrapperNew.exe",
    "/curl", "/upload_control/download.blog", "/mipsel", "/w.sh", "////bin/support.client.exe",
    "/1.exe", "/Aqua.arm6", "/download", "/arm4", "/mig", "/sparc", "/arc", "/mpsl", "/1.sh",
    "/dwrioej/neon.sh4", "/dwrioej/neon.arc", "/dwrioej/neon.mips", "/dwrioej/neon.x86_64",
    "/dwrioej/neon.i686", "/dwrioej/neon.m68k", "/r", "/t", "/IMG001.exe", "/Aqua.arm4",
    "/koko4.exe", "/koko4.hta", "/bins/sora.arm", "/lol.arm7", "/harm5", "/lol.mpsl",
    "/lol.mips", "/bins.sh", "/x86_64", "/part/setup3755.msi", "/c", "/part/setup4726.msi",
    "/sh", "/k.sh", "/z.sh", "/Creation_Made_By_GrokAI.mp4%20%20%20OpenAI.com", "/k.php",
    "/Scripts/statement/ul397wfyb/", "/keygen.exe", "/download/kedadecoder.zip",
    "/pornhub_downloader.exe", "/install_python3.sh", "/c08hrgew4vlk.appspot.com/w/vzuEVaQ9St1OM0U.html",
    "/pt", "/Access/", "/contas.hlp/hkkru.html/", "/violate/support.html/",
    "/violate/appeal.html/", "/violate/page.html/", "/hhkruu.html/"
])

def is_suspicious_path(url: str) -> bool:
    try:
        path = urlparse(url).path.strip().lower()
        return path in SUSPICIOUS_PATHS
    except Exception:
        return False

@router.get("/analyze")
async def analyze_url(url: str):
    url = normalize_url(url)
    key = url_hash(url)

    result = state_redis.get(f"result:{key}")
    if result:
        return {"status": "done", "result": json.loads(result)}

    if state_redis.exists(f"lock:{key}"):
        return {"status": "analyzing"}

    if await is_blacklisted_url(url):
        result = {"malicious": True, "source": "blacklist"}
        state_redis.setex(f"result:{key}", TTL, json.dumps(result))
        return {"status": "done", "result": result}

    from MainServer.VirusTotal.virustotal_api import check_virustotal_url
    vt_result = check_virustotal_url(url)
    if isinstance(vt_result, dict):
        is_vt_malicious = vt_result.get("malicious", False)
    elif isinstance(vt_result, bool):
        is_vt_malicious = vt_result
        vt_result = {"malicious": vt_result}
    else:
        is_vt_malicious = False
        vt_result = {"malicious": False}

    if is_vt_malicious:
        state_redis.setex(f"result:{key}", TTL, json.dumps(vt_result))
        return {"status": "done", "result": vt_result}

    from MainServer.SafeBrowsing.google_api import check_google_safe_browsing_api
    gsb_blocked = check_google_safe_browsing_api(url)
    if isinstance(gsb_blocked, dict):
        is_gsb_malicious = gsb_blocked.get("malicious", False)
    elif isinstance(gsb_blocked, bool):
        is_gsb_malicious = gsb_blocked
    else:
        is_gsb_malicious = False

    if is_gsb_malicious:
        result = {"malicious": True, "source": "gsb"}
        state_redis.setex(f"result:{key}", TTL, json.dumps(result))
        return {"status": "done", "result": result}

    if await is_whitelisted_domain(url):
        if is_suspicious_path(url):
            state_redis.set(f"lock:{key}", 1)
            print(f"[🔒 LOCK 등록] {url} → path 의심")
            return {"status": "analyzing", "queued": True, "reason": "path suspicious"}
        else:
            try:
                result = {"malicious": False}
                state_redis.setex(f"result:{key}", TTL, json.dumps(result))
                print(f"[✅ Redis 저장 성공] {url} → 정상 URL (화이트리스트 + path 무해)")
                return {"status": "done", "result": result}
            except Exception as e:
                print(f"[❌ Redis 저장 실패] {url} → {str(e)}")
                return {"status": "error", "error": str(e)}

    state_redis.set(f"lock:{key}", 1)
    analyze_url_task.delay(url)
    return {"status": "analyzing", "queued": True}

@router.get("/check_result")
def check_result(url: str):
    norm_url = normalize_url(url)
    key = url_hash(norm_url)
    result = state_redis.get(f"result:{key}")
    if result:
        return {"status": "done", "result": json.loads(result)}
    elif state_redis.exists(f"lock:{key}"):
        return {"status": "analyzing"}
    else:
        return {"status": "not_found"}
