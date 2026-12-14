import sys

import torch
from transformers import LayoutLMv3ForTokenClassification, LayoutLMv3Processor

from file.label import FIELDS, LABELS, labeled_pages
from file.model import MODEL_DIR, encode, group, predict_tags

BASE = "microsoft/layoutlmv3-base"
EPOCHS = 15

train_pages, test_pages = [], []
for path in sys.argv[1:]:
    pages = list(labeled_pages(path))
    split = max(1, int(len(pages) * 0.8))
    train_pages += pages[:split]
    test_pages += pages[split:]
    print(path, "sahifa:", len(pages), "topilmagan:", sum(p["missed"] for p in pages))

processor = LayoutLMv3Processor.from_pretrained(BASE, apply_ocr=False)
model = LayoutLMv3ForTokenClassification.from_pretrained(BASE, num_labels=len(LABELS))
optimizer = torch.optim.AdamW(model.parameters(), lr=5e-5)

windows = []
for page in train_pages:
    enc = encode(processor, page, page["tags"])
    for i in range(len(enc["input_ids"])):
        windows.append({k: v[i:i + 1] for k, v in enc.items()})
print("train oynalari:", len(windows))

for epoch in range(EPOCHS):
    model.train()
    total = 0
    for i in torch.randperm(len(windows)).tolist():
        loss = model(**windows[i]).loss
        loss.backward()
        optimizer.step()
        optimizer.zero_grad()
        total += loss.item()
    print(f"epoch {epoch + 1}: loss {total / len(windows):.4f}", flush=True)
    model.save_pretrained(MODEL_DIR)
    processor.save_pretrained(MODEL_DIR)

real = group((p["words"], p["tags"]) for p in test_pages)
pred = group((p["words"], predict_tags(model, processor, p)) for p in test_pages)
found = {r["ID"]: r for r in pred}
print(f"test yozuvlari: {len(real)}, model topgani: {len(pred)}")
for field in FIELDS:
    have = [r for r in real if r[field]]
    if have:
        ok = sum(found.get(r["ID"], {}).get(field) == r[field] for r in have)
        print(f"{field}: {ok}/{len(have)}")