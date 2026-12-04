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

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")

# +254 7xx / +254 1xx, 254..., 07xx, 01xx; spaces, dots or dashes between groups.
PHONE = re.compile(r"(?<![\w+])(?:\+?254[\s.-]?|0)[17]\d{2}[\s.-]?\d{3}[\s.-]?\d{3}(?!\d)")

# Kenyan passports: one or two letters then 7 digits (e.g. AK1234567, A1234567).
PASSPORT = re.compile(r"\b[A-Z]{1,2}\d{7}\b", re.IGNORECASE)

# National ID: 7-8 digits standing alone, or 6-9 digits after an ID keyword.
ID_KEYWORD = re.compile(
    r"\b(?:national\s+id|id\s*(?:no\.?|number|#)?|huduma(?:\s+namba)?|maisha\s+namba)"
    r"\s*[:#]?\s*\d{6,9}\b",
    re.IGNORECASE,
)
ID_BARE = re.compile(r"(?<![\d/.-])\d{7,8}(?![\d/.-])")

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
    r"\b(?:born(?:\s+on|\s+in)?|d\.?o\.?b\.?|date\s+of\s+birth)\s*[:\-]?\s*"
    rf"(?:\d{{1,2}}\s+)?(?:(?:{_MONTHS})\.?\s+)?(?:19|20)\d{{2}}\b",
    re.IGNORECASE,
)

_NAME_WORD = r"[A-Z][a-z]+(?:[-'][A-Z]?[a-z]+)?"
HONORIFIC_NAME = re.compile(
    r"\b(?:Mr|Mrs|Ms|Miss|Dr|Mama|Baba|Mzee|Bi|Bw|Nurse|Sister)\.?\s+"
    rf"{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}}"
)
INTRODUCED_NAME = re.compile(
    r"\b(?:name\s+is|named|called|jina\s+(?:lake|langu)\s+ni)\s+"
    rf"{_NAME_WORD}(?:\s+{_NAME_WORD}){{0,2}}",
    re.IGNORECASE,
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
            cue = re.match(r"(?i)(name\s+is|named|called|jina\s+\w+\s+ni)\s+", m.group(0))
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
    text = _sub(PHONE, "phone", text, counts)
    text = _sub(PASSPORT, "passport", text, counts)
    text = _sub(ID_KEYWORD, "national_id", text, counts)
    text = _sub(DOB_CONTEXT, "date", text, counts)
    text = _sub(DATE, "date", text, counts)
    text = _sub(ID_BARE, "national_id", text, counts)
    text = _sub(HONORIFIC_NAME, "name", text, counts, keep_prefix=True)
    text = _sub(INTRODUCED_NAME, "name", text, counts, keep_prefix=True)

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
