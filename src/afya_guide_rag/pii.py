"""Remove personal identifiers from a question before it leaves the machine.

Runs on every question before retrieval, logging, caching or any API call.
Redacted values are replaced with a typed placeholder, e.g. [PHONE], and are
never stored. Rule-based, so it errs towards over-redacting; see README
"Known failure cases" for what it can miss (unusual names, spelled-out numbers).
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

_MONTHS = (
    "jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
    "sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?"
)

# Starts only at the beginning of a token. With \b instead, every dot inside a long dotted
# token restarted the scan ("a.a.a..." took minutes at 50k characters). Same matches otherwise.
EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")

# +254 7xx / +254 1xx, 254..., 07xx, 01xx; spaces, dots or dashes between groups.
PHONE = re.compile(r"(?<![\w+])(?:\+?254[\s.-]?|0)[17]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}(?!\d)")
# Landlines: 020 (Nairobi) or a county code 040-069, then 7 digits ("020 000 0123").
LANDLINE = re.compile(
    r"(?<![\w+])(?:\+?254[\s.-]?|0)(?:20|4[0-6]|5\d|6\d)[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"
)

# Kenyan passports: one or two letters then 7 digits (e.g. AK1234567, A1234567).
PASSPORT = re.compile(r"\b[A-Z]{1,2}\d{7}\b", re.IGNORECASE)

# Words that may sit between a cue and its number: "ID No.", "kitambulisho changu ni", "is".
_FILLER = r"(?:\s*(?:no\.?|number|namba|nambari|card|yangu|changu|ya|ni|is|[:#]))"
# National ID: 7-8 digits standing alone, or 6-9 digits after an ID keyword.
ID_KEYWORD = re.compile(
    r"\b(?:national\s+id|i\.d\.?|id|kitambulisho|kipande|huduma(?:\s+namba)?|maisha\s+namba)"
    rf"{_FILLER}{{0,4}}\s*\(?\d{{6,9}}\b",
    re.IGNORECASE,
)
# A trailing full stop ends a sentence; only a digit after it makes the number a decimal.
ID_BARE = re.compile(r"(?<![\d/-])(?<!\d[.,])\d{7,8}(?![\d/-]|[.,]\d)")
# SHA / SHIF / NHIF member numbers after a cue, then any other 9-12 digit number.
SHA_NHIF = re.compile(
    rf"\b(?:sha|shif|nhif|member){_FILLER}{{0,4}}\s*(?:\d{{4}}[\s-]\d{{3}}[\s-]\d{{3}}|\d{{6,12}})(?!\d)",
    re.IGNORECASE,
)
LONG_NUMBER = re.compile(r"(?<![\d/-])(?<!\d[.,])\d{9,12}(?![\d/-]|[.,]\d)")
# M-Pesa transaction codes: 3 letters, a digit, then 6 letters/digits with at least one letter.
MPESA_CODE = re.compile(
    r"(?<![A-Za-z0-9])(?![Kk][Ss][Hh])[A-Za-z]{3}\d(?=[A-Za-z0-9]{0,5}[A-Za-z])[A-Za-z0-9]{6}(?![A-Za-z0-9])"
)
# GPS: a decimal latitude/longitude pair, 3+ decimals each. Clinical decimals have 1-2 places.
GPS = re.compile(
    r"(?<![\d.])-?\d{1,2}\.\d{3,}°?[NSns]?(?:\s*[,;]\s*|\s+)(?:(?:long(?:itude)?|lon|lng)\s*:?\s*)?"
    r"-?\d{1,3}\.\d{3,}°?[EWew]?",
    re.IGNORECASE,
)

DATE = re.compile(
    r"\b(?:"
    r"\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)?\d{2}"  # 12/03/1985, 12-3-85
    r"|(?:19|20)\d{2}[/.-]\d{1,2}[/.-]\d{1,2}"  # 1985-03-12
    rf"|\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{_MONTHS})\.?,?\s+(?:19|20)\d{{2}}"
    rf"|(?:{_MONTHS})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+(?:19|20)\d{{2}}"
    r")\b",
    re.IGNORECASE,
)
DOB_CONTEXT = re.compile(
    r"\b(?:born(?:\s+on|\s+in)?|d\.?o\.?b\.?|date\s+of\s+birth|birth\s*date|birthday(?:\s+yangu)?"
    r"|(?:ni|a|tu|m|wa)lizaliwa|tarehe\s+ya\s+kuzaliwa|kuzaliwa)"
    r"(?:\s*(?:is|ni|:|-|tarehe|mwaka)){0,2}\s*"
    rf"(?:\d{{1,2}}\s+)?(?:(?:{_MONTHS})\.?\s+)?(?:19|20)\d{{2}}\b",
    re.IGNORECASE,
)

_NAME_WORD = r"[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)?"
HONORIFIC_NAME = re.compile(
    r"\b(?:Mr|Mrs|Ms|Miss|Dr|Mama|Baba|Mzee|Bi|Bw|Nurse|Sister)\.?\s+"
    rf"{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}}"
)
# A name after an introduction, in English, Kiswahili or Sheng, in any letter case (as before:
# this errs towards over-redacting the words that follow).
_INTRO_CUES = (
    r"name\s+is|name's|name\s*:|named|called|naitwa(?:nga)?|anaitwa|wananiita|"
    r"(?:ma)?jina\s+(?:lake|langu|yangu)\s+ni|jina\s*:"
)
# Ordinary words that follow a cue ("my name is not on the list") are not names.
_NOT_INTRO_NAMES = (
    r"not|now|still|also|already|on|in|at|the|and|but|missing|wrong|written|spelt|spelled|"
    r"listed|there|here|correct|different|same|bado|pia|kwenye|hapa|sasa"
)
INTRODUCED_NAME = re.compile(
    rf"\b(?i:{_INTRO_CUES})\s+(?!(?i:{_NOT_INTRO_NAMES})\b)"
    rf"(?i:{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}})"
)
# Weaker cues ("mimi ni", "call me", "niite") only count when a capitalised word follows.
CAPITALISED_CUE_NAME = re.compile(
    rf"\b(?i:mimi\s+ni|call\s+me|niite)\s+{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}}"
)
# Two or three capitalised words in a row, e.g. "Grace Akinyi".
NAME_SEQUENCE = re.compile(rf"\b{_NAME_WORD}(?:\s+{_NAME_WORD}){{1,2}}\b")

# Common Kenyan given names and surnames, caught even when they stand alone.
KNOWN_NAMES = frozenset(
    """
    achieng adhiambo akinyi akoth atieno awino anyango auma chebet chelangat cherono
    chepkoech jebet jepchirchir kiprop kiprono kipchumba kipkemboi kibet korir koech
    rotich ruto kamau kariuki karanja kimani kinyua maina mburu mugo muriuki mutua
    mwangi ndungu ngugi njoroge njeri njoki nyambura wairimu wambui wangari wanjiku
    wanjiru waweru gitau githinji macharia odhiambo ochieng otieno omondi onyango
    ouma owino oduor okoth okello opiyo otieno wafula wanyama wekesa barasa simiyu
    juma hassan mohamed omar abdi wanjala mutiso musyoka kilonzo mwende mueni nduku
    kioko mumbua kavata nekesa nafula nasimiyu wairimu moraa kemunto nyaboke bosibori
    """.split()
)

# Capitalised words that are not names: guidance vocabulary, places, months, days.
NOT_NAMES = frozenset(
    """
    who hearts pen kenya nairobi kisumu mombasa nakuru eldoret homa bay africa
    monday tuesday wednesday thursday friday saturday sunday january february march
    april may june july august september october november december
    type diabetes hypertension blood pressure insulin metformin aspirin statin
    community health worker promoter chw chp clinic hospital dispensary ministry
    can what how when where why which should does is are do if i my the a an
    """.split()
)

PLACEHOLDERS = {
    "email": "[EMAIL]",
    "phone": "[PHONE]",
    "passport": "[PASSPORT]",
    "national_id": "[ID]",
    "sha_nhif": "[SHA]",
    "mpesa_code": "[MPESA]",
    "gps": "[GPS]",
    "date": "[DATE]",
    "name": "[NAME]",
}


@dataclass
class ScrubResult:
    text: str
    counts: Counter = field(default_factory=Counter)

    @property
    def redacted(self) -> bool:
        return bool(self.counts)


def _sub(pattern: re.Pattern, kind: str, text: str, counts: Counter, keep_prefix=False) -> str:
    def repl(m: re.Match) -> str:
        counts[kind] += 1
        if keep_prefix:  # keep the cue words ("Mr", "name is") for readability
            first, _, _ = m.group(0).partition(" ")
            cue = re.match(rf"(?i)(?:{_INTRO_CUES}|mimi\s+ni|call\s+me|niite)\s+", m.group(0))
            prefix = cue.group(0) if cue else first + " "
            return prefix + PLACEHOLDERS[kind]
        return PLACEHOLDERS[kind]

    return pattern.sub(repl, text)


def _is_name_sequence(match: str) -> bool:
    words = match.split()
    return not any(w.lower() in NOT_NAMES for w in words)


def scrub(text: str) -> ScrubResult:
    counts: Counter = Counter()
    text = _sub(EMAIL, "email", text, counts)
    text = _sub(GPS, "gps", text, counts)
    text = _sub(PHONE, "phone", text, counts)
    text = _sub(LANDLINE, "phone", text, counts)
    text = _sub(MPESA_CODE, "mpesa_code", text, counts)
    text = _sub(PASSPORT, "passport", text, counts)
    text = _sub(ID_KEYWORD, "national_id", text, counts)
    text = _sub(SHA_NHIF, "sha_nhif", text, counts)
    text = _sub(DOB_CONTEXT, "date", text, counts)
    text = _sub(DATE, "date", text, counts)
    text = _sub(LONG_NUMBER, "national_id", text, counts)
    text = _sub(ID_BARE, "national_id", text, counts)
    text = _sub(HONORIFIC_NAME, "name", text, counts, keep_prefix=True)
    text = _sub(INTRODUCED_NAME, "name", text, counts, keep_prefix=True)
    text = _sub(CAPITALISED_CUE_NAME, "name", text, counts, keep_prefix=True)

    def seq(m: re.Match) -> str:
        if _is_name_sequence(m.group(0)):
            counts["name"] += 1
            return PLACEHOLDERS["name"]
        return m.group(0)

    text = NAME_SEQUENCE.sub(seq, text)

    def known(m: re.Match) -> str:
        if m.group(0).lower() in KNOWN_NAMES:
            counts["name"] += 1
            return PLACEHOLDERS["name"]
        return m.group(0)

    text = re.sub(r"\b[A-Za-z][a-z]+\b", known, text)
    return ScrubResult(text=text, counts=counts)
