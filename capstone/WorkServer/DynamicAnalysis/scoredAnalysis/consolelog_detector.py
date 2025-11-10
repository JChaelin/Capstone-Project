from playwright.sync_api import Page

def detect_console_log(page: Page) -> bool:
    log_count = 0
    MAX_LOG = 50

    def on_log(msg):
        nonlocal log_count
        if msg.type == "log":
            log_count += 1

    page.on("console", on_log)
    page.wait_for_timeout(7000)

    return log_count >= MAX_LOG