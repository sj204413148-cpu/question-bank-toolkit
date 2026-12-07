"""Import normalized JSONL into a SQLite question bank, overwriting duplicates.

The target schema (created when missing) mirrors a typical self-hosted
practice site: batches(subject, name) -> questions(...). Re-running an import
updates existing questions instead of duplicating them (fingerprint match),
so imports are idempotent and safe to reconcile repeatedly.

Usage: python dedup_import.py bank.db file1.jsonl [file2.jsonl ...]
"""

import json
import sqlite3
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

DDL = """
CREATE TABLE IF NOT EXISTS batches (
  id INTEGER PRIMARY KEY, subject TEXT, name TEXT, created_at TEXT, updated_at TEXT,
  UNIQUE(subject, name)
);
CREATE TABLE IF NOT EXISTS questions (
  id INTEGER PRIMARY KEY, batch_id INTEGER REFERENCES batches(id),
  prompt TEXT, material TEXT, options TEXT, answer TEXT, answer_index INTEGER,
  analysis TEXT, fingerprint TEXT UNIQUE
);
"""


def fingerprint(record):
    def norm(s):
        s = (s or "").lower()
        return "".join(ch for ch in s if not ch.isspace() and not unicodedata.category(ch).startswith(("P", "S")))

    kind = "O" if record.get("options") else "S"
    return norm(record.get("prompt")) + "|" + norm(record.get("material"))[:100] + "|" + kind


def main():
    db_path, files = sys.argv[1], sys.argv[2:]
    if not files:
        raise SystemExit("usage: dedup_import.py bank.db file1.jsonl [...]")
    db = sqlite3.connect(db_path)
    db.executescript(DDL)
    now = datetime.now(timezone.utc).isoformat()
    batch_cache = {}
    inserted = updated = 0
    with db:
        for name in files:
            for line in Path(name).read_text(encoding="utf-8-sig").splitlines():
                if not line.strip():
                    continue
                record = json.loads(line)
                key = (record.get("subject", ""), record.get("batch", ""))
                if key not in batch_cache:
                    db.execute(
                        "INSERT OR IGNORE INTO batches (subject, name, created_at, updated_at) VALUES (?,?,?,?)",
                        (*key, now, now),
                    )
                    batch_cache[key] = db.execute(
                        "SELECT id FROM batches WHERE subject=? AND name=?", key
                    ).fetchone()[0]
                fp = fingerprint(record)
                payload = (
                    batch_cache[key], record.get("prompt", ""), record.get("material", ""),
                    json.dumps(record.get("options") or [], ensure_ascii=False),
                    record.get("answer", ""), record.get("answer_index", -1),
                    record.get("analysis", ""), fp,
                )
                exists = db.execute("SELECT id FROM questions WHERE fingerprint=?", (fp,)).fetchone()
                if exists:
                    db.execute(
                        """UPDATE questions SET batch_id=?, prompt=?, material=?, options=?,
                           answer=?, answer_index=?, analysis=? WHERE fingerprint=?""",
                        payload,
                    )
                    updated += 1
                else:
                    db.execute(
                        """INSERT INTO questions (batch_id, prompt, material, options, answer,
                           answer_index, analysis, fingerprint) VALUES (?,?,?,?,?,?,?,?)""",
                        payload,
                    )
                    inserted += 1
    total = db.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    print(f"inserted {inserted}, updated {updated}, bank total {total}")


if __name__ == "__main__":
    main()
