"""Login and session handling for ShopLite."""

SUPPORTED_BROWSERS = ("chrome", "firefox", "edge")


def is_supported_browser(user_agent: str) -> bool:
    ua = user_agent.lower()
    return any(name in ua for name in SUPPORTED_BROWSERS)


def login(username: str, password: str, user_agent: str) -> dict:
    if not is_supported_browser(user_agent):
        return {"ok": False, "error": "Unsupported browser"}
    if not username or not password:
        return {"ok": False, "error": "Missing credentials"}
    return {"ok": True, "session": f"session-{username}"}
