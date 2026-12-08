"""Turn free-text Telegram tips into structured calls.

parse(text) -> dict | None, e.g.
  {"kind": "option", "underlying": "NIFTY", "strike": 26000, "opt": "CE", "expiry": None,
   "side": "BUY", "entry_mode": "above", "entry_lo": 170.0, "entry_hi": 170.0,
   "sl": 145.0, "targets": [190.0, 210.0], "horizon": "intraday", "sl_hidden": False}
kind: option | future | equity. Follow-up posts ("target achieved", "SL hit", "book profit") return None
from parse() and are classified separately by followup() so channel claims can be checked.
"""
from __future__ import annotations

import re

INDEXES = {"NIFTY": "NIFTY", "NIFTY50": "NIFTY", "BANKNIFTY": "BANKNIFTY", "BANK NIFTY": "BANKNIFTY",
           "BNF": "BANKNIFTY", "FINNIFTY": "FINNIFTY", "MIDCPNIFTY": "MIDCPNIFTY", "MIDCAP NIFTY": "MIDCPNIFTY",
           "SENSEX": "SENSEX", "BANKEX": "BANKEX", "MIDCP": "MIDCPNIFTY", "MIDCAP": "MIDCPNIFTY", "FINIFTY": "FINNIFTY"}
MONTHS = "JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC"
NUM = r"(\d{1,6}(?:\.\d{1,2})?)"

FOLLOWUP = re.compile(r"(target|tgt|t\d)\s*(\d\s*)?(achieved|hit|done|met)|sl\s*(hit|triggered)|stop\s*loss\s*(hit|triggered)|"
                      r"book(ed)?\s*(full\s*)?profit|exit|not\s*triggered|trailing|all\s*targets", re.I)
NOISE = re.compile(r"account\s*handling|join\s*(our|my|paid|premium|vip)|premium\s*(group|member|service)|"
                   r"contact|whatsapp|subscription|enrol|enroll|offer|discount|register\s*now", re.I)


def _f(x):
    try:
        return float(x.replace(",", ""))
    except (TypeError, ValueError):
        return None


def _num_after(pattern: str, s: str):
    m = re.search(pattern + r"\s*[:\-@=]?\s*(?:rs\.?\s*)?" + NUM, s, re.I)
    return _f(m.group(m.lastindex)) if m else None


def _targets(s: str) -> list[float]:
    m = re.search(r"\b(?:targets?|tgts?|tg\s*1|t\s*1|tp|t|view)\b\s*[:\-@=]?\s*((?:\d[\d.,]*\s*(?:[/\-,&+]|to|and|\s)\s*)*\d[\d.,]*)", s, re.I)
    out = []
    if m:
        out = [v for v in (_f(x) for x in re.findall(r"\d[\d.,]*", m.group(1))) if v]
    for k in re.findall(r"\b(?:tg|t|target)\s*[2-5]\s*[:\-@=]?\s*" + NUM, s, re.I):
        v = _f(k)
        if v and v not in out:
            out.append(v)
    return out


def horizon_of(s: str) -> str | None:
    s = s.lower()
    if "btst" in s or "stbt" in s:
        return "btst"
    if re.search(r"intra|scalp|jackpot|hero\s*zero|expiry", s):
        return "intraday"
    if re.search(r"positional|long\s*term|investment|delivery|\d+\s*-\s*\d+\s*(months|month)", s):
        return "positional"
    if re.search(r"swing|short\s*term|\d+\s*-\s*\d+\s*days|\d+\s*days|weeks?", s):
        return "swing"
    return None


def parse(text: str) -> dict | None:
    if not text or len(text) > 1500:
        return None
    s = " " + re.sub(r"[ -⁯←-⯿️\U0001f000-\U0001faff*_`|]", " ", text) + " "
    s = re.sub(r"\s+", " ", s)
    if FOLLOWUP.search(s) and not re.search(r"\b(buy|sell)\b.*\b(sl|stop ?loss)\b", s, re.I):
        return None
    side = "SELL" if re.search(r"\b(sell|short)\b", s, re.I) and not re.search(r"\bbuy\b", s, re.I) else \
        ("BUY" if re.search(r"\b(buy|long|above|accumulate)\b", s, re.I) else None)
    if not side and re.search(r"\b(CE|PE|CALLS?|PUTS?)\b", s, re.I) and re.search(r"\b(sl|support|tgt|target|view)\b", s, re.I):
        side = "BUY"  # option calls written without the word "buy" (e.g. "BANKNIFTY 59500 CE 735-750 SUPPORT 600 VIEW 800")
    if not side:
        return None

    # pull out explicit expiry dates like (01DEC26) / 16 Dec 2026 so their digits are not read as prices
    exp_date = None
    md = re.search(r"\(?\b(\d{1,2})\s?(" + MONTHS + r")\s?(20\d{2}|\d{2})\b\)?", s, re.I)
    if md and not re.search(rf"[A-Z]\s?{md.group(1)}\s?{md.group(2)}\s?\d{{3,6}}\s?(CE|PE)", s, re.I):
        yr = int(md.group(3)) % 100 + 2000
        exp_date = f"{yr}-{['JAN','FEB','MAR','APR','MAY','JUN','JUL','AUG','SEP','OCT','NOV','DEC'].index(md.group(2).upper()) + 1:02d}-{int(md.group(1)):02d}"
        s = s.replace(md.group(0), " ")
    call = {"kind": None, "underlying": None, "strike": None, "opt": None, "expiry": None, "expiry_date": exp_date, "side": side,
            "entry_mode": None, "entry_lo": None, "entry_hi": None, "sl": None, "targets": [],
            "horizon": horizon_of(s), "sl_hidden": bool(re.search(r"\b(sl|stop ?loss|risk)\s*[:\-]?\s*(paid|vip|premium)", s, re.I))}

    # options, compact form: SBIN26DEC1160CE / NIFTY2612026000PE / BANKNIFTY 26 DEC 60000 CE
    m = re.search(rf"\b([A-Z][A-Z&\-]{{1,14}})\s?(\d{{2}})\s?({MONTHS})\s?(\d{{2,6}}(?:\.\d+)?)\s?(CE|PE)\b", s, re.I)
    if m:
        call.update(kind="option", underlying=m.group(1).upper(), strike=_f(m.group(4)), opt=m.group(5).upper(),
                    expiry=f"{m.group(2)}{m.group(3).upper()}")
    else:
        m = re.search(r"\b([A-Z][A-Z&\-]{1,14}|BANK NIFTY|MIDCAP NIFTY)\s+(\d{2,6}(?:\.\d+)?)\s*(CE|PE|CALLS?|PUTS?)\b", s, re.I)
        if m and m.group(1).upper() not in {"BUY", "SELL", "AGAIN", "ADD", "FRESH", "NEW", "SL", "TGT"}:
            opt = "CE" if m.group(3).upper().startswith(("CE", "CALL")) else "PE"
            call.update(kind="option", underlying=m.group(1).upper(), strike=_f(m.group(2)), opt=opt)
        else:  # "BUY AGAIN PUTS 23900" / "buy 23900 puts": take the index named anywhere in the post
            m = re.search(r"\b(CE|PE|CALLS?|PUTS?)\s+(\d{4,6})\b", s, re.I) or re.search(r"\b(\d{4,6})\s+(CE|PE|CALLS?|PUTS?)\b", s, re.I)
            if m:
                a, b = m.group(1), m.group(2)
                strike, typ = (b, a) if a[0].isalpha() else (a, b)
                low = s.lower()
                und = "BANKNIFTY" if "bank" in low else "SENSEX" if "sensex" in low else "FINNIFTY" if "fin" in low \
                    else "MIDCPNIFTY" if "midc" in low else "NIFTY" if "nifty" in low else None
                if und:
                    call.update(kind="option", underlying=und, strike=_f(strike),
                                opt="CE" if typ.upper().startswith(("CE", "CALL")) else "PE")
    if call["kind"] == "option":
        call["underlying"] = INDEXES.get(call["underlying"], call["underlying"])
    else:
        fut = re.search(r"\b(?!BUY\b|SELL\b)([A-Z][A-Z&\-]{1,14})\s+(fut|futures?)\b", s, re.I)
        m = re.search(r"\b(?:buy|sell|short|long|accumulate)\s+(?:in\s+)?(?:cash\s+)?([A-Z][A-Za-z&\-]{1,19})\b", s, re.I)
        sym = (fut.group(1) if fut else (m.group(1) if m else None))
        lead = re.match(r"\s*([A-Za-z][A-Za-z&\-]{1,19})\s*[-:]?\s*(?:cmp|cash|above)\b", s, re.I)
        if lead and lead.group(1).upper() not in {"BUY", "SELL", "EQUITY", "STOCK", "TODAY", "PICK"}:
            sym = lead.group(1)  # "DCG - cmp 65.25 ..." / "Aplltd cash above 1075"
        if not sym or re.fullmatch(r"\d.*", sym or "") or sym.upper() in {"RANGE", "AGAIN", "NOW", "AT"}:
            m = re.search(r"\b([A-Z][A-Z&\-]{2,19})\s+(?:above|below|near|@|cmp|buy|sell)\b", s)
            sym = m.group(1) if m else None
        if not sym or sym.upper() in {"ABOVE", "BELOW", "NEAR", "CMP", "CALL", "THE", "IN", "AT", "NOW", "ONLY"}:
            return None
        call.update(kind="future" if fut else "equity", underlying=sym.upper())
        call["underlying"] = INDEXES.get(call["underlying"], call["underlying"])

    # entry
    m = re.search(r"\b(above|over|cross(?:es)?|break(?:s|out)?\s*above)\s*[:\-@]?\s*" + NUM, s, re.I)
    if m:
        call.update(entry_mode="above", entry_lo=_f(m.group(2)), entry_hi=_f(m.group(2)))
    else:
        for m in re.finditer(r"\b(below|under)\s*[:\-@]?\s*" + NUM, s, re.I):
            if not re.search(r"(sl|stop\s*loss|stoploss|support)\s*$", s[max(0, m.start() - 14):m.start()], re.I):
                call.update(entry_mode="below", entry_lo=_f(m.group(2)), entry_hi=_f(m.group(2)))
                break
    opt_word = r"(?:CE|PE|CALLS?|PUTS?)\b"
    if not call["entry_mode"]:
        m = re.search(r"(?:@|\bcmp\b|\bnear\b|\bat\b|\bprice\b|\bentry\b|\brange\b|\bbuy\b[^\d]{0,25}?)\s*[:\-]?\s*(?:rs\.?\s*)?"
                      + NUM + r"(?:\s*(?:-|to|/)\s*" + NUM + ")?", s, re.I)
        lo = hi = None
        if m:
            lo, hi = _f(m.group(1)), _f(m.group(2)) if m.group(2) else _f(m.group(1))
        if call["kind"] == "option" and (not m or call["strike"] in (lo, hi)):
            # option premium is the first number after CE/PE ("BANKNIFTY 59500 CE 735-750", "23900 puts @ 62-67")
            lo = hi = None
            for m2 in re.finditer(opt_word + r"[^\d]{0,30}?" + NUM + r"(?:\s*(?:-|to|/)\s*" + NUM + ")?", s, re.I):
                if _f(m2.group(1)) != call["strike"]:
                    lo, hi = _f(m2.group(1)), _f(m2.group(2)) if m2.group(2) else _f(m2.group(1))
                    break
            if lo is None:  # "BUY AGAIN PUTS 23900 @ 65-70": first number after the strike
                m3 = re.search(r"\b" + str(int(call["strike"])) + r"\b[^\d]{0,25}?" + NUM + r"(?:\s*(?:-|to|/)\s*" + NUM + ")?", s)
                if m3:
                    lo, hi = _f(m3.group(1)), _f(m3.group(2)) if m3.group(2) else _f(m3.group(1))
        if lo and hi:
            call.update(entry_mode="range" if hi != lo else "at", entry_lo=min(lo, hi), entry_hi=max(lo, hi))
    call["sl"] = _num_after(r"\b(?:sl|stop\s*loss|stoploss|s/l|support)\b(?:\s*(?:below|under|at|close|on\s*closing))*", s)
    call["targets"] = [t for t in _targets(s) if t != call["sl"]][:5]
    if not call["entry_lo"]:
        return None
    # sanity: levels must be on the right side of entry
    e = call["entry_hi"]
    if call["side"] == "BUY":
        call["targets"] = [t for t in call["targets"] if t > e]
        if call["sl"] and call["sl"] >= call["entry_lo"]:
            call["sl"] = None
    else:
        call["targets"] = [t for t in call["targets"] if t < call["entry_lo"]]
        if call["sl"] and call["sl"] <= e:
            call["sl"] = None
    if not call["sl"] and not call["targets"]:
        return None
    return call


def followup(text: str) -> str | None:
    """Classify result posts so a channel's own claims can be compared with reality."""
    s = text.lower()
    if re.search(r"(sl|stop\s*loss)\s*(hit|triggered)|(?<!stop)(?<!stop )\bloss\b", s):
        return "claims_loss"
    if re.search(r"(target|tgt|t\d)\s*\d?\s*(achieved|hit|done|met)|all\s*targets|book(ed)?\s*(full\s*)?profit|jackpot|profit", s):
        return "claims_win"
    return None


def is_promo(text: str) -> bool:
    return bool(NOISE.search(text or ""))
