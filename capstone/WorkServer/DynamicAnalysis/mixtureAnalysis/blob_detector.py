from playwright.sync_api import sync_playwright

def detect_blob_execution(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        page.add_init_script("""
            (() => {
                const originalEval = window.eval;
                window.__blobJSEvalExecuted = false;

                window.eval = function(script) {
                    if (script.includes('blob:')) {
                        window.__blobJSEvalExecuted = true;
                    }
                    return originalEval(script);
                };

                const originalWorker = window.Worker;
                if (originalWorker) {
                    window.Worker = function(scriptUrl) {
                        if (scriptUrl && scriptUrl.startsWith("blob:")) {
                            window.__blobJSEvalExecuted = true;
                        }
                        return new originalWorker(scriptUrl);
                    };
                }
            })();
        """)

        try:
            page.goto(url, timeout=15000)
            page.wait_for_timeout(7000)
            blob_js_executed = page.evaluate("() => window.__blobJSEvalExecuted || false")
        finally:
            browser.close()

        return {
            "url": url,
            "blob_js_executed": blob_js_executed,
            "malicious": blob_js_executed,
            "reason": "조건부 악성 - blob: JS 실행" if blob_js_executed else None
        }