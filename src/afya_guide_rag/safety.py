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
_UNITS = r"mg|mcg|µg|micrograms?|milligrams?|g|units?|iu|ml"
_DOSE_AMOUNT = re.compile(rf"\b\d+(?:\.\d+)?\s?(?:{_UNITS})\b", re.IGNORECASE)

_DOSING_QUESTION = [
    re.compile(r"\b(?:dose|doses|dosage|dosing|titrat\w*)\b", re.IGNORECASE),
    _DOSE_AMOUNT,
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
    _DOSE_AMOUNT,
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
