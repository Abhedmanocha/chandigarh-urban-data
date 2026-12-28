"""Text from Master Plan PDFs, repairing the shifted font used in parts of them.

Some pages use a font whose codes are shifted: 29 places for ASCII and 30 for MacRoman
letters. "qltkpefm=lc=jrii^kmro" is "TOWNSHIP OF MULLANPUR".
"""
import re


def unshift(s):
    out = []
    for ch in s:
        if ch in "\n":
            out.append(ch); continue
        try:
            b = ch.encode("mac_roman")[0]
        except UnicodeEncodeError:
            out.append(ch); continue
        out.append(chr(b - 30) if b > 127 else chr(b - 29) if b >= 61 else chr(b - 29) if 45 <= b < 61 else ch)
    return "".join(out)


COMMON = re.compile(r"\b(the|of|and|to|in|for|is|road|sector|area|total)\b", re.I)


def fix(s):
    """Unshift a span only when that turns it into something more like English."""
    if not re.search(r"[~=^\u0080-\uffff]", s):
        return s
    t = unshift(s)
    good = lambda x: len(COMMON.findall(x)) * 3 + len(re.findall(r"[A-Za-z ]", x)) / max(len(x), 1)
    return t if good(t) > good(s) else s


NUM = re.compile(r"(?<![A-Za-z])[M-V](?:[KI]?[M-V])*(?![A-Za-z])")


def fix_number(tok):
    """'MKU' is 0.8 and 'OMMU' is 2008. Only for tokens on pages that use the shifted font."""
    return NUM.sub(lambda m: unshift(m.group()), tok)


def page_text(page):
    """Reading-order text, one fixed line per layout line."""
    lines = []
    for b in page.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(fix(sp["text"]) for sp in l["spans"]).strip()
            if t:
                lines.append(t)
    text = "\n".join(lines)
    return "\n".join(fix_number(l) for l in lines) if re.search(r"^K$|OMPN", text, re.M) else text
