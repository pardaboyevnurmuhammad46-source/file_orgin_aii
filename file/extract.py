from email.mime import image

import pdfplumber

def scale(word, page):
    box = [
        word["x0"] / page.width,
        word["top"] / page.height,
        word["x1"] / page.width,
        word["bottom"] / page.height,
    ]
    return [min(max(int(v * 1000), 0), 1000) for v in box]

def read_pages(path):
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            # words = page.extract_words()
            words = page.extract_words(use_text_flow = True)
            yield {
                "image": page.to_image(resolution=150).original.convert("RGB"),
                "words": [w["text"] for w in words],
                "boxes": [scale(w, page) for w in words],
            }