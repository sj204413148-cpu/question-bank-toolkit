"""Normalize loose question-bank exports into the unified JSONL schema.

Supported inputs:
- .jsonl / .json : objects with any of the common key aliases below
- .csv          : same aliases as column names (options joined by | or ||)

Usage: python normalize.py input.csv output.jsonl [--subject S] [--batch B]
See schema.md for the target format.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

ALIASES = {
    "prompt": ["prompt", "question", "title", "题干", "题目", "问题"],
    "material": ["material", "passage", "材料"],
    "options": ["options", "choices", "选项"],
    "answer": ["answer", "correct", "答案"],
    "analysis": ["analysis", "explanation", "解析"],
    "subject": ["subject", "科目"],
    "batch": ["batch", "source", "批次", "来源"],
}
LETTER = {c: i for i, c in enumerate("ABCDEFGH")}


def pick(row, field):
    for key in ALIASES[field]:
        if key in row and row[key] not in (None, ""):
            return row[key]
    return ""


def parse_options(raw):
    if isinstance(raw, list):
        return [str(o).strip() for o in raw if str(o).strip()]
    text = str(raw or "").strip()
    if not text:
        return []
    if text.startswith("["):
        try:
            value = json.loads(text)
            if isinstance(value, list):
                return [str(o).strip() for o in value]
        except json.JSONDecodeError:
            pass
    parts = re.split(r"\|\||\|", text)
    cleaned = []
    for part in parts:
        part = re.sub(r"^[A-H][.、．:：]\s*", "", part.strip())
        if part:
            cleaned.append(part)
    return cleaned


def resolve_answer(answer_raw, options):
    """Return (answer_text, answer_index). Subjective questions: (text, -1)."""
    text = str(answer_raw or "").strip()
    if not options:
        return text, -1
    if text in options:
        return text, options.index(text)
    if len(text) == 1 and text.upper() in LETTER and LETTER[text.upper()] < len(options):
        idx = LETTER[text.upper()]
        return options[idx], idx
    m = re.match(r"^([A-H])[.、．:：]", text)
    if m and LETTER[m.group(1)] < len(options):
        return options[LETTER[m.group(1)]], LETTER[m.group(1)]
    return text, -1


def convert(row, default_subject, default_batch):
    options = parse_options(pick(row, "options"))
    answer, answer_index = resolve_answer(pick(row, "answer"), options)
    return {
        "subject": str(pick(row, "subject") or default_subject),
        "batch": str(pick(row, "batch") or default_batch),
        "prompt": str(pick(row, "prompt")).strip(),
        "material": str(pick(row, "material")).strip(),
        "options": options,
        "answer": answer,
        "answer_index": answer_index,
        "analysis": str(pick(row, "analysis")).strip(),
    }


def read_rows(path):
    suffix = path.suffix.lower()
    if suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as fh:
            yield from csv.DictReader(fh)
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        yield from data if isinstance(data, list) else [data]
    else:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                yield json.loads(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--subject", default="")
    parser.add_argument("--batch", default="")
    args = parser.parse_args()
    count = skipped = 0
    with args.output.open("w", encoding="utf-8") as out:
        for row in read_rows(args.input):
            record = convert(row, args.subject, args.batch)
            if not record["prompt"]:
                skipped += 1
                continue
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    print(f"wrote {count} records, skipped {skipped} empty", file=sys.stderr)


if __name__ == "__main__":
    main()
