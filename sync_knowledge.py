"""Polite, same-domain website indexer. Run manually before deploying/redeploying."""
from __future__ import annotations

import argparse
import os
import re
import time
import xml.etree.ElementTree as ET
from collections import deque
from io import BytesIO
from urllib.parse import urldefrag, urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

from db import connect, init_db, rebuild_chunks, split_text

BASE_URL = "https://www.nmrec.edu.in/"
ALLOWED_HOSTS = {"nmrec.edu.in", "www.nmrec.edu.in"}
USER_AGENT = "NMRECWebsiteKnowledgeBot/1.0 (polite public-page indexing; contact: info@nmrec.edu.in)"
SKIP_EXTENSIONS = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".mp4", ".mp3", ".zip", ".rar", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx")


def canonicalize(url: str) -> str | None:
    try:
        p = urlparse(url)
        if p.scheme not in {"http", "https"} or p.hostname not in ALLOWED_HOSTS:
            return None
        path = re.sub(r"/{2,}", "/", p.path or "/")
        if path.lower().endswith(SKIP_EXTENSIONS):
            return None
        if not path.lower().endswith(".pdf") and not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
            path += "/"
        # Drop tracking and query parameters; keep page identity canonical.
        return urlunparse(("https", "www.nmrec.edu.in", path, "", "", ""))
    except Exception:
        return None


def clean_html(html: str, url: str) -> dict[str, str] | None:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "form", "button"]):
        tag.decompose()
    # Remove navigation and page furniture, but preserve footer contact details.
    for tag in soup.find_all(["nav", "header"]):
        tag.decompose()
    for el in soup.select(".cookie-notice, .cookie-banner, .share-buttons, .social-icons, .breadcrumb, .breadcrumbs, .menu-toggle"):
        el.decompose()
    title = (soup.title.get_text(" ", strip=True) if soup.title else "").strip() or url
    main = soup.find("main") or soup.select_one("article, .entry-content, .site-main, #content, .content-area") or soup.body or soup
    text = re.sub(r"[ \t\xa0]+", " ", main.get_text("\n", strip=True))
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    text = "\n".join(line for line in lines if line)
    # Keep only substantive pages.
    if len(text) < 160:
        return None
    return {"url": url, "title": title[:300], "content": text[:250000]}


def sitemap_urls(session: requests.Session, robots_url: str) -> list[str]:
    sitemap_candidates: list[str] = []
    try:
        r = session.get(robots_url, timeout=12)
        if r.ok:
            for line in r.text.splitlines():
                if line.lower().startswith("sitemap:"):
                    sitemap_candidates.append(line.split(":", 1)[1].strip())
    except requests.RequestException:
        pass
    sitemap_candidates.extend([
        "https://www.nmrec.edu.in/wp-sitemap.xml",
        "https://www.nmrec.edu.in/sitemap_index.xml",
        "https://www.nmrec.edu.in/sitemap.xml",
    ])
    seen_maps: set[str] = set()
    pages: list[str] = []
    while sitemap_candidates and len(pages) < 3000:
        sitemap = sitemap_candidates.pop(0)
        if sitemap in seen_maps:
            continue
        seen_maps.add(sitemap)
        try:
            r = session.get(sitemap, timeout=15)
            if not r.ok or "xml" not in r.headers.get("Content-Type", "").lower() and not r.text.lstrip().startswith("<?xml"):
                continue
            root = ET.fromstring(r.content)
            for loc in root.iter():
                if loc.tag.lower().endswith("loc") and loc.text:
                    found = loc.text.strip()
                    if found.lower().endswith(".xml") and len(sitemap_candidates) < 80:
                        sitemap_candidates.append(found)
                    else:
                        u = canonicalize(found)
                        if u:
                            pages.append(u)
        except (requests.RequestException, ET.ParseError, ValueError):
            continue
    return list(dict.fromkeys(pages))


def parse_pdf(response: requests.Response, url: str) -> dict[str, str] | None:
    if len(response.content) > 15 * 1024 * 1024:
        return None
    try:
        reader = PdfReader(BytesIO(response.content))
        parts = []
        for page in reader.pages[:120]:
            parts.append(page.extract_text() or "")
        content = "\n".join(parts)
        if len(content.strip()) < 100:
            return None
        title = url.rsplit("/", 1)[-1].replace("-", " ").replace("_", " ") or "NMREC PDF"
        return {"url": url, "title": title[:300], "content": content[:250000]}
    except Exception:
        return None


def crawl(max_pages: int, delay: float) -> list[dict[str, str]]:
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,application/xml;q=0.9,*/*;q=0.8"})
    robots = RobotFileParser()
    robots_url = "https://www.nmrec.edu.in/robots.txt"
    try:
        rr = session.get(robots_url, timeout=12)
        if rr.ok:
            robots.parse(rr.text.splitlines())
        else:
            # If robots is inaccessible, keep the crawl small and polite.
            robots.parse(["User-agent: *", "Allow: /"])
    except requests.RequestException:
        robots.parse(["User-agent: *", "Allow: /"])
    sitemap = sitemap_urls(session, robots_url)
    queue = deque([canonicalize(BASE_URL)] + sitemap[:max_pages * 2])
    queue = deque(u for u in queue if u)
    visited: set[str] = set()
    indexed: dict[str, dict[str, str]] = {}
    while queue and len(visited) < max_pages:
        url = queue.popleft()
        if not url or url in visited:
            continue
        visited.add(url)
        if not robots.can_fetch(USER_AGENT, url):
            continue
        try:
            response = session.get(url, timeout=20, allow_redirects=True, stream=False)
        except requests.RequestException as exc:
            print(f"[skip] {url} ({exc.__class__.__name__})")
            time.sleep(delay)
            continue
        if not response.ok:
            print(f"[skip] {response.status_code} {url}")
            time.sleep(delay)
            continue
        final_url = canonicalize(response.url)
        if final_url:
            url = final_url
        ctype = response.headers.get("Content-Type", "").lower()
        page = None
        if "application/pdf" in ctype or url.lower().endswith(".pdf"):
            page = parse_pdf(response, url)
        elif "text/html" in ctype or "application/xhtml" in ctype or not ctype:
            page = clean_html(response.text, url)
            soup = BeautifulSoup(response.text, "html.parser")
            for a in soup.find_all("a", href=True):
                child = canonicalize(urljoin(url, a["href"]))
                if child and child not in visited and len(queue) < max_pages * 3:
                    queue.append(child)
        if page:
            indexed[url] = page
            print(f"[indexed {len(indexed):03d}] {page['title'][:70]} — {url}")
        time.sleep(max(0.0, delay))
    return list(indexed.values())


def main() -> None:
    parser = argparse.ArgumentParser(description="Index public NMREC website pages into the local SQLite knowledge base.")
    parser.add_argument("--max-pages", type=int, default=int(os.getenv("CRAWL_MAX_PAGES", "250")))
    parser.add_argument("--delay", type=float, default=float(os.getenv("CRAWL_DELAY_SECONDS", "0.25")))
    args = parser.parse_args()
    from dotenv import load_dotenv
    load_dotenv()

    print(f"Crawling {BASE_URL} (max {args.max_pages} pages). This can take a while on a slow connection.")
    pages = crawl(max(1, min(args.max_pages, 1000)), max(0.1, args.delay))
    conn = connect()
    try:
        init_db(conn)
        # Refresh the index from official seed excerpts plus the freshly crawled public pages.
        conn.execute("DELETE FROM pages")
        from db import _insert_seed_pages
        _insert_seed_pages(conn)
        for page in pages:
            conn.execute(
                """INSERT INTO pages(url,title,content,updated_at) VALUES(?,?,?,CURRENT_TIMESTAMP)
                   ON CONFLICT(url) DO UPDATE SET title=excluded.title,content=excluded.content,updated_at=CURRENT_TIMESTAMP""",
                (page["url"], page["title"], page["content"]),
            )
        chunks = rebuild_chunks(conn)
        conn.commit()
        total_pages = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    finally:
        conn.close()
    print(f"Done. Stored {total_pages} pages and {chunks} searchable text chunks in knowledge.db.")
    print("Add knowledge.db to your deployment repository so the indexed content is included in the build.")
    if not pages:
        print("WARNING: No live website pages were fetched. The app still has the built-in official contact/overview excerpts; retry from a computer with internet access.")


if __name__ == "__main__":
    main()
