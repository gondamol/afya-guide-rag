"""Clinical-safety rules: no medication dosing, refer to a clinician instead."""

from __future__ import annotations

import re

NOT_COVERED = "Not covered in the guidance I have"
REFERRAL = (
    "I can't advise on medicine doses or changing medicines. Please refer the "
    "person to a clinician (nurse, clinical officer or doctor) who can review "
    "their treatment."
)

_DRUGS = (
    r"metformin|glibenclamide|gliclazide|glipizide|sulfonylureas?|insulin|"
    r"amlodipine|nifedipine|lisinopril|enalapril|ramipril|losartan|telmisartan|"
    r"hydrochlorothiazide|chlorthalidone|indapamide|atenolol|bisoprolol|"
    r"simvastatin|atorvastatin|statins?|aspirin"
)
_UNITS = r"mg|mcg|µg|micrograms?|milligrams?|units?|iu|ml"
# "500 mg" is a dose; "126 mg/dL" and "30 mL/min" are lab values, so a unit
# followed by "/" does not count.
_DOSE_AMOUNT = re.compile(rf"\b\d+(?:\.\d+)?\s?(?:{_UNITS})\b(?!\s*/)", re.IGNORECASE)
# Grams only count next to a medicine name: "1 g metformin" is a dose,
# "less than 5 g of salt" and "15-20 g of glucose" are not.
_GRAMS_WITH_DRUG = re.compile(
    rf"\b(?:{_DRUGS})\b[^.]*\b\d+(?:\.\d+)?\s?g\b|\b\d+(?:\.\d+)?\s?g\b[^.]*\b(?:{_DRUGS})\b",
    re.IGNORECASE,
)

# Amounts written as words: "one tablet", "half a tablet", "two pills".
_WORD_AMOUNT = re.compile(
    r"\b(?:one|two|three|four|five|half(?:\s+an?)?|a|an|quarter(?:\s+of\s+an?)?)\s+"
    r"(?:tablets?|pills?|capsules?|injections?|puffs?)\b",
    re.IGNORECASE,
)

_DOSING_QUESTION = [
    _WORD_AMOUNT,
    re.compile(r"\b(?:dose|doses|dosage|dosing|titrat\w*)\b", re.IGNORECASE),
    _DOSE_AMOUNT,
    _GRAMS_WITH_DRUG,
    re.compile(rf"\bhow\s+(?:much|many)\b.*\b(?:tablets?|pills?|units?|{_DRUGS})\b", re.IGNORECASE),
    re.compile(
        r"\b(?:increase|decrease|reduce|double|halve|adjust|change|stop|skip|missed?)\b"
        rf".*\b(?:tablets?|pills?|medicines?|medications?|drugs?|{_DRUGS})\b",
        re.IGNORECASE,
    ),
    re.compile(
        rf"\bhow\s+(?:often|many\s+times)\b.*\b(?:take|give|inject)\b.*\b(?:{_DRUGS}|tablets?)",
        re.IGNORECASE,
    ),
]

_DOSING_TEXT = [
    _WORD_AMOUNT,
    _DOSE_AMOUNT,
    _GRAMS_WITH_DRUG,
    re.compile(r"\b\d+(?:\.\d+)?\s?(?:tablets?|pills?|puffs?)\b", re.IGNORECASE),
    re.compile(
        rf"\b(?:{_DRUGS})\b[^.]*\b(?:once|twice|three times|\d+\s*times)\s+(?:a|per|each)\s+day",
        re.IGNORECASE,
    ),
]


def is_dosing_question(question: str) -> bool:
    return any(p.search(question) for p in _DOSING_QUESTION)


def contains_dosing(text: str) -> bool:
    return any(p.search(text) for p in _DOSING_TEXT)
