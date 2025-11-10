from playwright.sync_api import sync_playwright

def detect_blob_signal(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        try:
            page.goto(url, timeout=15000)
            page.wait_for_timeout(7000)
            html = page.content()
            blob_url_inserted = "blob:" in html
        finally:
            browser.close()

        return {
            "url": url,
            "blob_url_inserted": blob_url_inserted
        }