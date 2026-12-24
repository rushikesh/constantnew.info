#!/usr/bin/env python3
"""Pull every feed in site/feeds.json into site/data/<id>.json.

A feed that fails keeps the copy already in site/data, so one bad source
never blanks a tab. site/data/status.json records how each feed is doing.
"""
import calendar
import html
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import feedparser
import requests

SITE = Path(__file__).resolve().parent.parent / "site"
DATA = SITE / "data"
USER_AGENT = "ConstantNewInfo-feed-reader/1.0"
TIMEOUT = 15
MAX_BYTES = 10_000_000
SUMMARY_CHARS = 400
# Hosts that rate-limit: seconds to wait between requests to them.
HOST_DELAY = {"www.reddit.com": 6, "www.youtube.com": 1}

IMG = re.compile(r"""<img\b[^>]*?\bsrc=["']([^"']+)["']""", re.I)
COMMENTS = re.compile(r"""<a\b[^>]*?href=["']([^"']+)["'][^>]*>([^<]*comment[^<]*)</a>""", re.I)
TRACKERS = ("feedburner.com/~", "feeds.feedburner.com", "doubleclick.net", "/pixel", "feedsportal.com")


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def plain(text):
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text or "", flags=re.I | re.S)
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text).strip()


def web_url(url, base=""):
    url = html.unescape((url or "").strip())
    if not url:
        return ""
    url = urljoin(base, url)
    return url if urlsplit(url).scheme in ("http", "https") else ""


def find_image(entry, markup, base):
    candidates = [t.get("url") for t in entry.get("media_thumbnail", [])]
    for media in entry.get("media_content", []) + entry.get("enclosures", []):
        url = media.get("url") or media.get("href")
        kind = media.get("medium") or media.get("type") or ""
        if kind.startswith("image") or re.search(r"\.(jpe?g|png|gif|webp)(\?|$)", url or "", re.I):
            candidates.append(url)
    candidates += IMG.findall(markup)
    for url in candidates:
        url = web_url(url, base)
        if url and not any(t in url for t in TRACKERS):
            return re.sub(r"^http:", "https:", url)  # the site is served over https
    return ""


def to_item(entry, base):
    link = web_url(entry.get("link"), base)
    title = plain(entry.get("title"))
    if not link or not title:
        return None
    summary = entry.get("summary") or ""
    markup = summary + "".join(c.get("value", "") for c in entry.get("content", []))
    text = plain(summary)
    if len(text) > SUMMARY_CHARS:
        text = text[:SUMMARY_CHARS].rsplit(" ", 1)[0] + "…"
    comments = COMMENTS.search(markup)
    when = entry.get("published_parsed") or entry.get("updated_parsed")
    return {
        "link": link,
        "title": title,
        "summary": text,
        "image": find_image(entry, markup, base),
        "comments": web_url(entry.get("comments") or (comments and comments[1]), base),
        "date": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(calendar.timegm(when))) if when else "",
    }


def download(url):
    """Return (items, final_url); raise ValueError with a short reason on failure."""
    problem = "unknown"
    for attempt in range(2):
        if attempt:
            time.sleep(2)
        try:
            with requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT, stream=True) as r:
                if r.status_code != 200:
                    problem = f"HTTP {r.status_code}"
                    if r.status_code < 500:
                        break  # blocked, rate-limited or gone: retrying won't help
                    continue
                body = b""
                for chunk in r.iter_content(65536):
                    body += chunk
                    if len(body) > MAX_BYTES:
                        raise ValueError("feed too large")
                headers = {"content-type": r.headers.get("content-type", ""), "content-location": r.url}
                final = r.url
        except requests.RequestException as e:
            problem = type(e).__name__
            continue
        entries = feedparser.parse(body, response_headers=headers).entries
        items = [i for i in (to_item(e, final) for e in entries) if i]
        if items:
            return items, final
        raise ValueError("no entries")
    raise ValueError(problem)


def fetch_host(host, urls):
    """Fetch one host's URLs in turn. After a 429, stop asking that host."""
    results, limited = {}, False
    for n, url in enumerate(urls):
        if limited:
            results[url] = ValueError("skipped: host rate-limited")
            continue
        if n:
            time.sleep(HOST_DELAY.get(host, 0))
        try:
            results[url] = download(url)
        except Exception as e:  # one malformed feed must not stop the run
            results[url] = e if isinstance(e, ValueError) else ValueError(f"{type(e).__name__}: {e}")
            limited = str(e) == "HTTP 429"
    return results


def write_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tmp.replace(path)


def main():
    config = json.loads((SITE / "feeds.json").read_text(encoding="utf-8"))
    feeds = [f for s in config["news"] for f in s["feeds"]] + config["images"] + config["videos"]
    DATA.mkdir(exist_ok=True)
    status_file = DATA / "status.json"
    previous = json.loads(status_file.read_text())["feeds"] if status_file.exists() else {}

    hosts = {}
    for url in dict.fromkeys(u for f in feeds for u in f["urls"]):
        hosts.setdefault(urlsplit(url).hostname, []).append(url)
    fetched = {}
    with ThreadPoolExecutor(16) as pool:
        for part in pool.map(lambda h: fetch_host(*h), hosts.items()):
            fetched.update(part)

    status, ok = {}, 0
    for feed in feeds:
        good = [fetched[u] for u in feed["urls"] if not isinstance(fetched[u], ValueError)]
        errors = sorted({str(fetched[u]) for u in feed["urls"] if isinstance(fetched[u], ValueError)})
        entry = {"title": feed["title"], "last_success": previous.get(feed["id"], {}).get("last_success", "")}
        if good:
            items = [i for part, _ in good for i in part]
            saved = DATA / f"{feed['id']}.json"
            if errors and saved.exists():  # some sources failed: keep their earlier items
                links = {i["link"] for i in items}
                items += [i for i in json.loads(saved.read_text(encoding="utf-8")) if i["link"] not in links]
            if len(feed["urls"]) > 1 or feed.get("newest_first"):
                items.sort(key=lambda i: i["date"], reverse=True)
            write_json(DATA / f"{feed['id']}.json", items[: feed["limit"]])
            entry.update(last_success=now(), newest=max(i["date"] for i in items), source=good[0][1])
            ok += 1
        if errors:
            entry["error"] = "; ".join(errors)
        status[feed["id"]] = entry

    keep = {f["id"] for f in feeds} | {"status"}
    for old in DATA.glob("*.json"):
        if old.stem not in keep:
            old.unlink()
    write_json(status_file, {"updated": now(), "ok": ok, "total": len(feeds), "feeds": status})

    lines = [f"{ok} of {len(feeds)} feeds updated", "", "| Feed | Problem | Last success |", "|---|---|---|"]
    lines += [f"| {i} | {s['error']} | {s['last_success'] or 'never'} |" for i, s in status.items() if "error" in s]
    report = "\n".join(lines)
    print(report)
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as f:
            f.write(report + "\n")


if __name__ == "__main__":
    sys.exit(main())
