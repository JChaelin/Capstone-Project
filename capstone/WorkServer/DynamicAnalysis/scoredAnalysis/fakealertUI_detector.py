from playwright.sync_api import Page

def detect_fake_alert_ui(page: Page) -> bool:
    NOTIF_HOOK_JS = """
    const original = Notification.requestPermission;
    Notification.requestPermission = function() {
        window.__notif_count__ = (window.__notif_count__ || 0) + 1;
        return original.apply(this, arguments);
    }
    """

    page.add_init_script(NOTIF_HOOK_JS)
    page.wait_for_timeout(7000)

    notif_count = page.evaluate("window.__notif_count__ || 0")
    return notif_count >= 3