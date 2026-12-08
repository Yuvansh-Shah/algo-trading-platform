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
           "SENSEX": "SENSEX", "BANKEX": "BANKEX"}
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
    m = re.search(r"\b(?:targets?|tgts?|tg\s*1|t\s*1|tp|t)\b\s*[:\-@=]?\s*((?:\d[\d.,]*\s*(?:[/\-,&+]|to|and|\s)\s*)*\d[\d.,]*)", s, re.I)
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
        m = re.search(r"\b([A-Z][A-Z&\-]{1,14}|BANK NIFTY|MIDCAP NIFTY)\s+(\d{2,6}(?:\.\d+)?)\s*(CE|PE|CALL|PUT)\b", s, re.I)
        if m:
            opt = {"CALL": "CE", "PUT": "PE"}.get(m.group(3).upper(), m.group(3).upper())
            call.update(kind="option", underlying=m.group(1).upper(), strike=_f(m.group(2)), opt=opt)
    if call["kind"] == "option":
        call["underlying"] = INDEXES.get(call["underlying"], call["underlying"])
    else:
        fut = re.search(r"\b(?!BUY\b|SELL\b)([A-Z][A-Z&\-]{1,14})\s+(fut|futures?)\b", s, re.I)
        m = re.search(r"\b(?:buy|sell|short|long|accumulate)\s+(?:in\s+)?(?:cash\s+)?([A-Z][A-Za-z&\-]{1,19})\b", s, re.I)
        sym = (fut.group(1) if fut else (m.group(1) if m else None))
        if not sym or re.fullmatch(r"\d.*", sym or ""):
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
        m = re.search(r"\b(below|under)\s*[:\-@]?\s*" + NUM, s, re.I)
        if m:
            call.update(entry_mode="below", entry_lo=_f(m.group(2)), entry_hi=_f(m.group(2)))
    if not call["entry_mode"]:
        m = re.search(r"(?:@|\bcmp\b|\bnear\b|\bat\b|\bprice\b|\bentry\b|\brange\b|\bbuy\b[^\d]{0,25}?)\s*[:\-]?\s*(?:rs\.?\s*)?"
                      + NUM + r"(?:\s*(?:-|to|/)\s*" + NUM + ")?", s, re.I)
        if m:
            lo, hi = _f(m.group(1)), _f(m.group(2)) if m.group(2) else _f(m.group(1))
            if call["kind"] == "option" and call["strike"] in (lo, hi):
                m2 = re.search(r"(?:CE|PE)\b[^\d]{0,30}?" + NUM + r"(?:\s*(?:-|to|/)\s*" + NUM + ")?", s, re.I)
                if m2:
                    lo, hi = _f(m2.group(1)), _f(m2.group(2)) if m2.group(2) else _f(m2.group(1))
            if lo and hi:
                call.update(entry_mode="range" if hi != lo else "at", entry_lo=min(lo, hi), entry_hi=max(lo, hi))
    call["sl"] = _num_after(r"\b(?:sl|stop\s*loss|stoploss|s/l)\b", s)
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
