from playwright.sync_api import Page

def detect_malicious_file(response) -> bool:
    content_type = response.headers.get("content-type", "")
    malicious_types = [
        "application/zip",
        "application/octet-stream",
        "application/vnd.android.package-archive"
    ]
    return any(mt in content_type for mt in malicious_types)
