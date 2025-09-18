import feedparser, httpx
from newspaper import Article

def fetch_rss(feed_url: str, limit: int = 20):
    d = feedparser.parse(feed_url)
    for e in d.entries[:limit]:
        yield {
            "title": e.get("title") or "",
            "summary": e.get("summary", "") or "",
            "link": e.get("link"),
            "published_parsed": getattr(e, "published_parsed", None),
        }

def extract_fulltext(url: str, fallback: str = "") -> str:
    try:
        art = Article(url); art.download(); art.parse()
        return art.text.strip() or fallback
    except Exception:
        return fallback
