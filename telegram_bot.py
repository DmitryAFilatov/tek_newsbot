import httpx, html
from tenacity import retry, stop_after_attempt, wait_exponential_jitter
from config import BOT_TOKEN, CHAT_ID

@retry(stop=stop_after_attempt(3), wait=wait_exponential_jitter(1,4))
def send_html(text: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": CHAT_ID, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    with httpx.Client(timeout=30) as s:
        r = s.post(url, data=data); r.raise_for_status()

def render_post(js: dict, source_url: str) -> str:
    title = html.escape(js.get("title_ru") or "")
    summary = html.escape(js.get("summary_ru") or "")
    cat = js.get("category") or ""
    tags = " ".join(f"#{t.replace('#','').strip()}" for t in (js.get("hashtags") or [])[:5])
    return f"<b>{title}</b>\n\n{summary}\n\nИсточник: {source_url}\n{cat} {tags}"
