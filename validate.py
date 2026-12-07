"""Validate a normalized JSONL question bank and report problems + duplicates.

Usage: python validate.py bank.jsonl
Exit code 1 when hard errors exist (empty prompt, objective answer missing).
"""

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path


def fingerprint(record):
    def norm(s):
        s = (s or "").lower()
        return "".join(ch for ch in s if not ch.isspace() and not unicodedata.category(ch).startswith(("P", "S")))

    kind = "O" if record.get("options") else "S"
    return norm(record.get("prompt")) + "|" + norm(record.get("material"))[:100] + "|" + kind


def main():
    path = Path(sys.argv[1])
    errors, warnings = [], []
    seen = {}
    subjects = Counter()
    total = 0
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        total += 1
        try:
            record = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"line {number}: invalid JSON ({exc})")
            continue
        subjects[record.get("subject", "")] += 1
        if not str(record.get("prompt", "")).strip():
            errors.append(f"line {number}: empty prompt")
        options = record.get("options") or []
        idx = record.get("answer_index", -1)
        if options:
            if not (0 <= idx < len(options)):
                errors.append(f"line {number}: objective question without a valid answer_index")
            elif record.get("answer") and record["answer"] != options[idx]:
                warnings.append(f"line {number}: answer text does not match options[answer_index]")
            if len(set(options)) != len(options):
                warnings.append(f"line {number}: duplicated option text")
        fp = fingerprint(record)
        if fp in seen:
            warnings.append(f"line {number}: duplicate fingerprint of line {seen[fp]}")
        else:
            seen[fp] = number
    print(f"total: {total}")
    print("subjects:", dict(subjects))
    print(f"errors: {len(errors)}")
    for item in errors[:50]:
        print("  E", item)
    print(f"warnings: {len(warnings)}")
    for item in warnings[:50]:
        print("  W", item)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
