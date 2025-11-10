# WorkServer/DynamicAnalysis/directAnalysis/direct_analysis.py

from playwright.async_api import Page, BrowserContext

async def detect_download(page: Page):
    downloads = []
    page.on("download", lambda download: downloads.append(download.url))
    return lambda: len(downloads) > 0

async def detect_redirect(page: Page):
    redirect_count = {"count": 0}
    MAX_REDIRECTS = 5

    def on_nav(frame):
        redirect_count["count"] += 1
        print(f"📌 Redirect 감지: {redirect_count['count']} - {frame.url}", flush=True)

    page.on("framenavigated", on_nav)
    return lambda: redirect_count["count"] >= MAX_REDIRECTS

async def detect_popup(context: BrowserContext):
    popup_count = {"count": 0}
    MAX_POPUPS = 5

    def on_popup(popup):
        popup_count["count"] += 1
        print(f"🔍 팝업 감지: {popup_count['count']} - {popup.url}", flush=True)

    context.on("page", on_popup)
    return lambda: popup_count["count"] >= MAX_POPUPS

async def detect_dom_mutation(page: Page):
    MUTATION_OBSERVER_JS = """
    let count = 0;
    const observer = new MutationObserver(mutations => {
        count += mutations.length;
        window.__mutationCount__ = count;
    });
    observer.observe(document.body, { childList: true, subtree: true });
    """
    await page.add_init_script(MUTATION_OBSERVER_JS)

    async def check():
        count = await page.evaluate("window.__mutationCount__ || 0")
        return int(count) >= 100

    return check

async def run_direct_detections(page: Page, context: BrowserContext) -> dict:
    try:
        download_check = await detect_download(page)
        redirect_check = await detect_redirect(page)
        popup_check = await detect_popup(context)
        dom_mutation_check = await detect_dom_mutation(page)

        await page.wait_for_timeout(7000)

        download = download_check()
        redirect = redirect_check()
        popup = popup_check()
        dom_mutation = await dom_mutation_check()

        is_malicious = any([download, redirect, popup, dom_mutation])
        reason = "early_trigger" if is_malicious else "clean"

        print(f"[+] 최종 탐지 결과 → download: {download}, redirect: {redirect}, popup: {popup}, dom_mutation: {dom_mutation}", flush=True)

        return {
            "download": download,
            "redirect": redirect,
            "popup": popup,
            "dom_mutation": dom_mutation,
            "is_malicious": is_malicious,
            "reason": reason
        }

    except Exception as e:
        print("⚠️ run_direct_detections 예외:", e, flush=True)
        return {
            "download": False,
            "redirect": False,
            "popup": False,
            "dom_mutation": False,
            "is_malicious": True,
            "reason": f"exception:{str(e)}"
        }



