"""SQLite storage and simple full-text keyword search for the NMREC widget."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DATABASE_PATH", str(BASE_DIR / "knowledge.db")))
SEED_PATH = BASE_DIR / "data" / "seed_pages.json"

STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "is", "are", "was", "were", "be", "been",
    "being", "do", "does", "did", "can", "could", "would", "should", "will", "what",
    "which", "who", "whom", "whose", "when", "where", "why", "how", "i", "we", "you",
    "they", "he", "she", "it", "my", "our", "your", "their", "me", "us", "them",
    "for", "to", "of", "in", "on", "at", "by", "with", "from", "about", "into", "as",
    "this", "that", "these", "those", "please", "tell", "give", "show", "me", "kindly",
    "college", "nmrec", "nalla", "malla", "reddy", "engineering"
}
SYNONYMS = {
    "fee": {"fees", "tuition", "tuitionfee", "cost"},
    "fees": {"fee", "tuition", "tuitionfee", "cost"},
    "admission": {"admissions", "apply", "application", "counselling", "counseling", "eapcet"},
    "admissions": {"admission", "apply", "application", "counselling", "counseling", "eapcet"},
    "counselling": {"counseling", "code", "codes", "eapcet", "ecet", "tsicet", "tspgecet"},
    "counseling": {"counselling", "code", "codes", "eapcet", "ecet", "tsicet", "tspgecet"},
    "contact": {"phone", "mobile", "email", "address", "reach", "telephone"},
    "phone": {"contact", "mobile", "telephone"},
    "placements": {"placement", "career", "jobs", "training", "internship"},
    "placement": {"placements", "career", "jobs", "training", "internship"},
    "department": {"departments", "branch", "branches", "course", "courses", "program", "programs"},
    "course": {"courses", "program", "programs", "branch", "department"},
}


def connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn: sqlite3.Connection | None = None) -> None:
    owns = conn is None
    conn = conn or connect()
    try:
        conn.execute("""CREATE TABLE IF NOT EXISTS pages (
            url TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            FOREIGN KEY(url) REFERENCES pages(url) ON DELETE CASCADE
        )""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_chunks_url ON chunks(url)")
        conn.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
            title, content, url UNINDEXED, tokenize='unicode61 remove_diacritics 2'
        )""")
        conn.commit()
        _insert_seed_pages(conn)
        _ensure_fts_consistent(conn)
        conn.commit()
    finally:
        if owns:
            conn.close()


def _insert_seed_pages(conn: sqlite3.Connection) -> None:
    if not SEED_PATH.exists():
        return
    try:
        seed = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    for page in seed:
        if not all(page.get(k) for k in ("url", "title", "content")):
            continue
        conn.execute(
            "INSERT OR IGNORE INTO pages(url,title,content) VALUES(?,?,?)",
            (page["url"], page["title"], page["content"]),
        )


def split_text(text: str, chunk_size: int = 1500, overlap: int = 180) -> list[str]:
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + chunk_size)
        if end < len(text):
            boundary = text.rfind(". ", start + int(chunk_size * 0.6), end)
            if boundary > start:
                end = boundary + 1
        part = text[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks


def rebuild_chunks(conn: sqlite3.Connection) -> int:
    conn.execute("DELETE FROM chunks_fts")
    conn.execute("DELETE FROM chunks")
    pages = conn.execute("SELECT url,title,content FROM pages ORDER BY url").fetchall()
    count = 0
    for page in pages:
        for content in split_text(page["content"]):
            cur = conn.execute(
                "INSERT INTO chunks(url,title,content) VALUES(?,?,?)",
                (page["url"], page["title"], content),
            )
            rowid = cur.lastrowid
            conn.execute(
                "INSERT INTO chunks_fts(rowid,title,content,url) VALUES(?,?,?,?)",
                (rowid, page["title"], content, page["url"]),
            )
            count += 1
    conn.commit()
    return count


def _ensure_fts_consistent(conn: sqlite3.Connection) -> None:
    page_count = conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]
    chunk_count = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
    fts_count = conn.execute("SELECT COUNT(*) FROM chunks_fts").fetchone()[0]
    if page_count and (chunk_count == 0 or fts_count != chunk_count):
        rebuild_chunks(conn)


def original_query_terms(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    return list(dict.fromkeys(word for word in words if len(word) >= 2 and word not in STOP_WORDS))[:12]


def canonical_word(word: str) -> str:
    word = word.lower()
    if word == "counseling":
        return "counselling"
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def word_set(text: str) -> set[str]:
    return {canonical_word(w) for w in re.findall(r"[a-zA-Z0-9]+", text.lower()) if len(w) > 1}


def normalize_tokens(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9]+", text.lower())
    result: list[str] = []
    for word in words:
        if len(word) < 2 or word in STOP_WORDS:
            continue
        result.append(word)
        result.extend(sorted(SYNONYMS.get(word, set())))
    # Stable, unique terms only, while preserving query order.
    return list(dict.fromkeys(result))[:28]


def search_knowledge(question: str, limit: int = 5) -> list[dict[str, Any]]:
    terms = normalize_tokens(question)
    if not terms:
        return []
    # Quoting each token prevents punctuation and operators from altering the FTS query.
    fts_query = " OR ".join('"' + t.replace('"', '""') + '"' for t in terms)
    conn = connect()
    try:
        try:
            rows = conn.execute(
                """SELECT c.url, c.title, c.content, bm25(chunks_fts, 4.0, 1.0, 0.0) AS rank
                   FROM chunks_fts JOIN chunks c ON c.id = chunks_fts.rowid
                   WHERE chunks_fts MATCH ? ORDER BY rank LIMIT ?""",
                (fts_query, max(limit * 4, 12)),
            ).fetchall()
        except sqlite3.OperationalError:
            rows = []
        # Score by the user's original terms, not only by expanded synonyms.
        primary_terms = original_query_terms(question) or terms
        scored: list[tuple[float, sqlite3.Row]] = []
        for row in rows:
            title_words = word_set(row["title"])
            content_words = word_set(row["content"])
            expanded_words = {canonical_word(t) for t in terms}
            present = expanded_words.intersection(title_words | content_words)
            primary_words = [canonical_word(t) for t in primary_terms]
            distinct_primary = [t for t in primary_words if t in title_words or t in content_words]
            overlap = len(set(distinct_primary)) / max(1, min(3, len(set(primary_words))))
            title_bonus = sum(1 for t in primary_words if t in title_words) * 0.12
            score = overlap + title_bonus
            if present:
                scored.append((score, row))
        scored.sort(key=lambda item: item[0], reverse=True)
        output: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for score, row in scored:
            key = (row["url"], row["content"][:160])
            if key in seen:
                continue
            seen.add(key)
            if score < 0.4:
                continue
            output.append({"url": row["url"], "title": row["title"], "content": row["content"], "score": round(score, 3)})
            if len(output) >= limit:
                break
        return output
    finally:
        conn.close()


def upsert_pages(pages: list[dict[str, str]], replace_all: bool = False) -> int:
    conn = connect()
    try:
        init_db(conn)
        if replace_all:
            conn.execute("DELETE FROM pages")
        count = 0
        for p in pages:
            url, title, content = p.get("url", ""), p.get("title", ""), p.get("content", "")
            if not url or not title or len(content.strip()) < 50:
                continue
            conn.execute(
                """INSERT INTO pages(url,title,content,updated_at) VALUES(?,?,?,CURRENT_TIMESTAMP)
                   ON CONFLICT(url) DO UPDATE SET title=excluded.title, content=excluded.content, updated_at=CURRENT_TIMESTAMP""",
                (url, title[:300], content[:250000]),
            )
            count += 1
        rebuild_chunks(conn)
        conn.commit()
        return count
    finally:
        conn.close()


def database_stats() -> dict[str, int]:
    conn = connect()
    try:
        init_db(conn)
        return {
            "pages": int(conn.execute("SELECT COUNT(*) FROM pages").fetchone()[0]),
            "chunks": int(conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]),
        }
    finally:
        conn.close()
