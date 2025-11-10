from playwright.sync_api import sync_playwright
from urllib.parse import urlparse

# 도메인 비교 함수
def is_external_url(main_url, sub_url):
    try:
        main_host = urlparse(main_url).hostname
        sub_host = urlparse(sub_url).hostname
        return main_host != sub_host and sub_host is not None
    except Exception:
        return False

# iframe 중첩 탐지 함수 (재귀)
def check_deep_iframe(frame, main_url, depth=0):
    suspicious = False
    results = []

    for child in frame.child_frames:
        iframe_url = child.url
        if is_external_url(main_url, iframe_url):
            results.append((depth + 1, iframe_url))

        # 재귀적으로 더 깊이 탐색
        child_suspicious, child_results = check_deep_iframe(child, main_url, depth + 1)
        suspicious = suspicious or child_suspicious
        results.extend(child_results)

    # 조건: 깊이 3 이상이고 모두 외부 도메인인 경우
    if depth >= 2 and all(is_external_url(main_url, f[1]) for f in results):
        suspicious = True

    return suspicious, results

# 통합 탐지 함수
def detect_iframe_anomalies(url):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        auto_submit_detected = False
        external_iframe_found = False
        deep_external_suspicious = False
        deep_iframe_chain = []

        # 자동 제출 탐지용 스크립트 삽입
        page.add_init_script("""
            const originalSubmit = HTMLFormElement.prototype.submit;
            HTMLFormElement.prototype.submit = function() {
                window.__autoFormSubmitDetected = true;
                return originalSubmit.apply(this, arguments);
            };
            setTimeout(() => {
                if (!window.__autoFormSubmitDetected) {
                    window.__autoFormSubmitDetected = false;
                }
            }, 7000);
        """)

        try:
            page.goto(url, timeout=15000)
            page.wait_for_timeout(7000)

            main_url = page.url
            frames = page.frames

            # 외부 iframe + 자동 form 제출 탐지
            for frame in frames:
                if frame == page.main_frame:
                    continue

                iframe_url = frame.url
                if not iframe_url:
                    continue

                if is_external_url(main_url, iframe_url):
                    external_iframe_found = True
                    print(f"[+] 외부 iframe 탐지됨: {iframe_url}")

                    try:
                        auto_submit = frame.evaluate("() => window.__autoFormSubmitDetected || false")
                        if auto_submit:
                            auto_submit_detected = True
                            print("[⚠️] 자동 form 제출 탐지됨")
                    except Exception as e:
                        print(f"[!] iframe 분석 실패: {e}")

            # 중첩 iframe 탐지
            deep_external_suspicious, deep_iframe_chain = check_deep_iframe(page.main_frame, main_url)
            if deep_external_suspicious:
                print("⚠️ [의심 탐지] iframe 3단계 이상 중첩 + 외부 도메인 프레임 구성")
                for depth, iframe_url in deep_iframe_chain:
                    print(f"  - Depth {depth}: {iframe_url}")

        finally:
            browser.close()

        return {
            "url": url,
            "external_iframe": external_iframe_found,
            "auto_form_submit": auto_submit_detected,
            "deep_external_iframe_detected": deep_external_suspicious,
            "malicious": (external_iframe_found and auto_submit_detected) or deep_external_suspicious
        }
