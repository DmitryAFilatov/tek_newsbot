import time

def _lower_join(*parts): return " ".join(p.lower() for p in parts if p)

def score(entry: dict, keywords_cfg: dict) -> float:
    text = _lower_join(entry.get("title",""), entry.get("summary",""))
    kw_groups = keywords_cfg.get("keywords", {}).get("must_any", [])
    kw_hits = sum(any(k in text for k in group) for group in kw_groups)

    recency = 0.0
    ts = None
    if entry.get("published_parsed"):
        ts = time.mktime(entry["published_parsed"])
    if ts:
        age_h = max(0, (time.time() - ts)/3600)
        recency = max(0, 24 - age_h)/24
    return kw_hits*2 + recency

def dedup(entries):
    seen = set()
    out = []
    for e in entries:
        key = (e.get("link") or "")[:200]
        if key and key not in seen:
            seen.add(key); out.append(e)
    return out
