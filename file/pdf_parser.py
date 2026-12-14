import re
import subprocess

LABELS = ["Имя", "Статусы взаимодействий", "Источник", "Учетная запись", "Фотографии",
          "Исходный файл", "Создано", "Изменено", "Идентификатор пользователя",
          "Телефон", "Эл. почта", "Веб-адрес"]
LABEL_RE = re.compile(r"(?m)^(" + "|".join(LABELS) + r"):[ \t]*")
SUB_KEYS = ["Instagram Id", "Username", "WhatsApp User Id", "Facebook Id", "Identifier",
            "Additional Name", "Searchable Name", "Biography", "External Url", "Phone",
            "Email", "InteractionC"]
SUB_RE = re.compile(r"(?m)^(" + "|".join(SUB_KEYS) + r")[: \n]")


def squash(v):
    return re.sub(r"\s+", "", v or "")


def spaced(v):
    return re.sub(r"\s+", " ", v or "").strip()


def read_text(path):
    res = subprocess.run(["pdftotext", "-raw", path, "-"], capture_output=True,
                         text=True, encoding="utf-8", check=True)
    pages = []
    for page in res.stdout.split("\f"):
        lines = page.rstrip().split("\n")
        if re.fullmatch(r"\d{3}", lines[-1].strip()):
            lines = lines[:-1]
        pages.append("\n".join(lines))
    text = "\n".join(pages)
    text = re.sub(r"Идентификатор\s*\nпользователя:", "Идентификатор пользователя:", text)
    text = re.sub(r"Статусы\s*\nвзаимодействий:", "Статусы взаимодействий:", text)
    text = re.sub(r"Searchable\s*\nName:", "Searchable Name:", text)
    return re.sub(r"(?m)^0\n(?=Biography:)", "", text)


def find_email(value):
    value = squash(re.sub(r"^\s*Email", "", value))
    m = re.search(r"[\w.+-]+@[\w-]+(?:\.[a-z]+)+", value)
    return m.group(0) if m else ""


def find_address(value, email):
    if not email:
        return ""
    lines = [x.strip() for x in re.sub(r"^\s*Email\s*", "", value).split("\n") if x.strip()]
    seen = ""
    while lines and len(seen) < len(email):
        seen += lines.pop(0).replace(" ", "")
    tail = " ".join(lines).split("Biography:")[0].strip()
    return re.sub(r"[,\s]*\b0$", "", tail).strip(" ,")


def parse_record(num, block):
    parts = LABEL_RE.split(re.sub(r"^\d+ ", "", block))
    f = dict(zip(parts[1::2], parts[2::2]))

    ids = {}
    ident = re.sub(r"^\s*Идентификатор\s+пользователя\s*", "",
                   f.get("Идентификатор пользователя", ""))
    chunks = SUB_RE.split(ident)
    for key, value in zip(chunks[1::2], chunks[2::2]):
        ids[key] = value.split("InteractionC:")[0]

    web = re.search(r"https?://\S+", squash(f.get("Веб-адрес")).replace("Telegram", " ", 1))
    web = web.group(0) if web else ""
    url = re.search(r"External Url:\s*(https?://\S+(?:\n[^\s:]+(?=\n|\Z))*)", block)
    if url and not web:
        web = squash(url.group(1))

    email = find_email(f.get("Эл. почта", ""))
    bio = re.search(r"Biography:\s*(.*?)(?=External Url:|\Z)", block, re.S)
    source = spaced(f.get("Источник"))

    return {
        "ID": num,
        "NAME": spaced(f.get("Имя")),
        "STATUS": spaced(f.get("Статусы взаимодействий")),
        "SOURCE": "" if source == "AddressBook" else source,
        "CREATED": spaced(f.get("Создано")),
        "MODIFIED": spaced(f.get("Изменено")),
        "PHONE": re.sub(r"^[^\d+]+", "", spaced(f.get("Телефон") or ids.get("Phone"))),
        "WHATSAPP": squash(ids.get("WhatsApp User Id")),
        "USERNAME": squash(ids.get("Username")) or spaced(ids.get("Searchable Name")),
        "EMAIL": email,
        "WEB": web,
        "ADDRESS": find_address(f.get("Эл. почта", ""), email),
        "BIO": spaced(bio.group(1)) if bio else "",
    }


def parse(path):
    text = read_text(path)
    starts = [(m.start(), m.group(1)) for m in re.finditer(r"(?m)^(\d+) Имя:", text)]
    ends = [pos for pos, _ in starts[1:]] + [len(text)]
    return [parse_record(num, text[pos:end]) for (pos, num), end in zip(starts, ends)]