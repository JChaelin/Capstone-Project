from .fileresponse_detector import detect_malicious_file
from .consolelog_detector import detect_console_log
from .fakealertUI_detector import detect_fake_alert_ui
from .blob_detector import detect_blob_signal
from .webrtc_detector import detect_webrtc_behavior
from playwright.sync_api import Page

HELPER_SIGNAL_THRESHOLD = 5

def run_combined_helper_signals(page: Page, responses: list, url: str) -> dict:
    score = 0
    result = {}

    for r in responses:
        if detect_malicious_file(r):
            result["file_response"] = True
            score += 3
            break
    else:
        result["file_response"] = False

    if detect_console_log(page):
        result["console_log"] = True
        score += 2
    else:
        result["console_log"] = False

    if detect_fake_alert_ui(page):
        result["fake_alert_ui"] = True
        score += 2
    else:
        result["fake_alert_ui"] = False

    blob_result = detect_blob_signal(url)
    if blob_result.get("blob_url_inserted"):
        result["blob_url"] = True
        score += 2
    else:
        result["blob_url"] = False

    webrtc_result = detect_webrtc_behavior(url)
    if webrtc_result.get("webrtc_leak_detected"):
        result["webrtc_leak"] = True
        score += 2
    else:
        result["webrtc_leak"] = False

    result["score"] = score
    result["is_malicious"] = score >= HELPER_SIGNAL_THRESHOLD
    return result
