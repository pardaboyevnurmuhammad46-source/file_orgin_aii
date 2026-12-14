import torch
from transformers import LayoutLMv3ForTokenClassification, LayoutLMv3Processor

from .extract import read_pages
from .label import FIELDS, LABELS

MODEL_DIR = "model"
JOIN_WITHOUT_SPACE = {"EMAIL", "WEB", "USERNAME", "WHATSAPP"}

_processor = None
_model = None


def get_model_and_processor():
    global _processor, _model
    if _processor is None or _model is None:
        _processor = LayoutLMv3Processor.from_pretrained(MODEL_DIR, apply_ocr=False)
        _model = LayoutLMv3ForTokenClassification.from_pretrained(MODEL_DIR)
    return _model, _processor


def encode(processor, page, tags=None):
    extra = {}
    if tags:
        extra["word_labels"] = [LABELS.index(t) for t in tags]
    enc = processor(page["image"], page["words"], boxes=page["boxes"],
                    truncation=True, padding="max_length", max_length=512, stride=128,
                    return_overflowing_tokens=True, return_offsets_mapping=True,
                    return_tensors="pt", **extra)
    enc.pop("offset_mapping")
    enc.pop("overflow_to_sample_mapping")
    if isinstance(enc["pixel_values"], list):
        enc["pixel_values"] = torch.stack([torch.as_tensor(x) for x in enc["pixel_values"]])
    return enc


def predict_tags(model, processor, page):
    enc = encode(processor, page)
    tags = [None] * len(page["words"])
    model.eval()
    for i in range(len(enc["input_ids"])):
        batch = {k: v[i:i + 1] for k, v in enc.items()}
        with torch.no_grad():
            best = model(**batch).logits[0].argmax(-1).tolist()
        for token, word in enumerate(enc.word_ids(i)):
            if word is not None and tags[word] is None:
                tags[word] = LABELS[best[token]]
    return [t or "O" for t in tags]


def group(pages):
    records = []
    for words, tags in pages:
        for word, tag in zip(words, tags):
            if tag == "O":
                continue
            prefix, field = tag.split("-")
            if (field == "ID" and prefix == "B") or not records:
                records.append({f: [] for f in FIELDS})
            records[-1][field].append(word)
    return [{f: ("" if f in JOIN_WITHOUT_SPACE else " ").join(r[f]) for f in FIELDS}
            for r in records]



from .phone import pretty_number


def extract_file(path):
    model, processor = get_model_and_processor()
    pages = [(p["words"], predict_tags(model, processor, p))
             for p in read_pages(path) if p["words"]]
    # return FIELDS, group(pages)
    rows = group(pages)
    for r in rows:
        # r["PHONE"] = pretty_number(r["PHONE"])
        r["PHONE"] = pretty_number(r["PHONE"], r["WHATSAPP"])
    return FIELDS, rows
