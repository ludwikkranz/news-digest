"""Fetch the digest's RSS/Atom feeds and write data/latest.json plus a dated archive copy."""
import json, re, html, time, datetime as dt, pathlib, calendar
import feedparser

ROOT = pathlib.Path(__file__).parent
MAX_AGE_H = 96          # keep items from the last 4 days so catch-up has material
KEEP_DAYS = 14          # archive retention
UA = "news-digest-fetcher/1.0 (+personal RSS reader)"

def clean(text, n=400):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:n]

def first_link(raw):
    m = re.search(r'href="(https://[^"]+)"', raw or "")
    return html.unescape(m.group(1)) if m else ""

def when(e):
    for k in ("published_parsed", "updated_parsed"):
        t = e.get(k)
        if t:
            return dt.datetime.fromtimestamp(calendar.timegm(t), dt.timezone.utc)
    return None

def main():
    now = dt.datetime.now(dt.timezone.utc)
    feeds = json.loads((ROOT / "feeds.json").read_text())
    items, status = [], []
    for f in feeds:
        try:
            for attempt in range(3):  # hnrss in particular flakes now and then
                d = feedparser.parse(f["url"], agent=UA)
                if d.entries or not d.bozo:
                    break
                time.sleep(5)
            if d.bozo and not d.entries:
                raise RuntimeError(str(d.get("bozo_exception", "parse error")))
            n = 0
            for e in d.entries:
                ts = when(e)
                if ts and (now - ts).total_seconds() > MAX_AGE_H * 3600:
                    continue
                items.append({
                    "feed": f["name"], "section": f["section"],
                    "title": clean(e.get("title"), 300),
                    "link": e.get("link", ""),
                    "published": ts.isoformat() if ts else None,
                    "summary": clean(e.get("summary")),
                    "comments": e.get("comments", ""),
                    # Techmeme and similar wrap the original article as the first link in the summary
                    "source_link": first_link(e.get("summary", "")),
                })
                n += 1
            status.append({"feed": f["name"], "ok": True, "items": n, "http": d.get("status")})
        except Exception as ex:  # one bad feed must not sink the run
            status.append({"feed": f["name"], "ok": False, "error": str(ex)[:200]})
    out = {"fetched_at": now.isoformat(), "status": status, "items": items}
    data = ROOT / "data"
    (data / "archive").mkdir(parents=True, exist_ok=True)
    (data / "latest.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
    (data / "archive" / f"{now:%Y-%m-%d}.json").write_text(json.dumps(out, ensure_ascii=False))
    cutoff = (now - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    for p in (data / "archive").glob("*.json"):
        if p.stem < cutoff:
            p.unlink()
    ok = sum(s["ok"] for s in status)
    print(f"{ok}/{len(status)} feeds ok, {len(items)} items")
    for s in status:
        if not s["ok"]:
            print("FAILED", s["feed"], s["error"])

if __name__ == "__main__":
    main()
