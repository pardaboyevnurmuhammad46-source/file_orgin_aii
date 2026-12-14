from .extract import read_pages
from .pdf_parser import parse

FIELDS = ["ID", "NAME", "STATUS", "SOURCE", "CREATED", "MODIFIED", "PHONE", "WHATSAPP",
          "USERNAME", "EMAIL", "WEB", "ADDRESS", "BIO"]
LABELS = ["O"] + [f"{p}-{f}" for f in FIELDS for p in "BI"]


def find(words, tags, value, start, end):
    target = "".join(value.split())
    for i in range(start, end):
        joined = ""
        for j in range(i, end):
            if tags[j] != "O":
                break
            joined += words[j]
            if joined.rstrip(",") == target:
                return i, j
            if not target.startswith(joined.rstrip(",")):
                break
    return None


def labeled_pages(path):
    records = {r["ID"]: r for r in parse(path)}
    for page in read_pages(path):
        words = page["words"]
        tags = ["O"] * len(words)
        missed = 0
        starts = [i for i, w in enumerate(words) if w in records and page["boxes"][i][0] < 60]
        for start, end in zip(starts, starts[1:] + [len(words)]):
            for field, value in records[words[start]].items():
                if not value:
                    continue
                found = find(words, tags, value, start, end)
                if found:
                    i, j = found
                    tags[i:j + 1] = [f"B-{field}"] + [f"I-{field}"] * (j - i)
                else:
                    missed += 1
        yield {**page, "tags": tags, "missed": missed}