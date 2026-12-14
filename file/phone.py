import re
import phonenumbers

# DEFAULT_COUNTRY_CODE = "998"
# LOCAL_LENGTH = 9
# MIN_DIGITS = 8
# PRETTY = False

HOME_REGION = "UZ"
TRUNK_REGION = "JP"
WA_RE = re.compile(r"^(\d{8,15})@s\.whatsapp\.net$")

def pretty_number(raw: str,  whatsapp: str = "") -> str:
    # if not raw:
    #     return ""
    # raw = raw.strip()
    raw = (raw or "").strip()
    digits = re.sub(r"\D", "", raw)

    region = None

    # if len(digits) < MIN_DIGITS:
    #     return ""
    #
    # if raw.startswith("+"):
    #     number = digits
    # elif len(digits) < LOCAL_LENGTH:
    #     number = DEFAULT_COUNTRY_CODE + digits
    # elif digits.startswith(DEFAULT_COUNTRY_CODE) and len(digits) == len(DEFAULT_COUNTRY_CODE) + LOCAL_LENGTH:
    #     number = digits
    # else:
    #     return digits
    #
    # if PRETTY and number.startswith(DEFAULT_COUNTRY_CODE):
    #     # number = number[len(DEFAULT_COUNTRY_CODE):]
    #     n = number[len(DEFAULT_COUNTRY_CODE):]
    #     return f"+{DEFAULT_COUNTRY_CODE} {n[:2]} {n[2:5]} {n[5:7]} {n[7:]}"
    # return "+" + number

    if raw.startswith("+"):
        region = None
    elif len(digits) == 9:
        region = HOME_REGION
    elif digits.startswith("0"):
        region = TRUNK_REGION

    if len(digits) >= 8:
        try:
            num = phonenumbers.parse(raw, region)
            if phonenumbers.is_valid_number(num):
                return phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164)
        except phonenumbers.NumberParseException:
            pass


    m = WA_RE.match(whatsapp or "")
    if m:
        return "+" + m.group(1)
    return ""