from playwright.sync_api import sync_playwright

def detect_webrtc_behavior(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # WebRTC 관련 행동 감지를 위한 스크립트 삽입
        page.add_init_script("""
            (() => {
                window.__webrtcLeakDetected = false;

                const originalRTCPeerConnection = window.RTCPeerConnection;
                const originalWebkitRTCPeerConnection = window.webkitRTCPeerConnection;

                function wrapRTC(originalConstructor) {
                    return function(...args) {
                        window.__webrtcLeakDetected = true;
                        return new originalConstructor(...args);
                    };
                }

                if (originalRTCPeerConnection) {
                    window.RTCPeerConnection = wrapRTC(originalRTCPeerConnection);
                }
                if (originalWebkitRTCPeerConnection) {
                    window.webkitRTCPeerConnection = wrapRTC(originalWebkitRTCPeerConnection);
                }
            })();
        """)

        try:
            page.goto(url, timeout=15000)
            page.wait_for_timeout(7000)

            leak_detected = page.evaluate("() => window.__webrtcLeakDetected || false")
            if leak_detected:
                print("[⚠️] WebRTC / IP Leak 시도 감지됨")

        finally:
            browser.close()

        return {
            "url": url,
            "webrtc_leak_detected": leak_detected
        }