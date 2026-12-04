"""The scrubber must remove identifiers before any API call. All values are fake."""

import pytest

from afya_guide_rag.pii import scrub


@pytest.mark.parametrize(
    "phone",
    [
        "+254712345678",
        "+254 712 345 678",
        "+254-712-345-678",
        "254712345678",
        "0712345678",
        "0712 345 678",
        "0712-345-678",
        "0112345678",
        "+254 112 345 678",
        "0798.765.432",
    ],
)
def test_kenyan_phone_formats_are_redacted(phone):
    result = scrub(f"Her number is {phone}, she missed her review.")
    assert "[PHONE]" in result.text
    assert phone not in result.text
    assert result.counts["phone"] == 1


@pytest.mark.parametrize(
    "text,secret",
    [
        ("My patient's ID is 23456789 and BP is high", "23456789"),
        ("national ID: 1234567, aged 54", "1234567"),
        ("ID no. 30123456", "30123456"),
        ("Huduma Namba 123456789", "123456789"),
    ],
)
def test_national_ids_are_redacted(text, secret):
    result = scrub(text)
    assert secret not in result.text
    assert result.counts["national_id"] == 1


@pytest.mark.parametrize("passport", ["AK1234567", "A1234567", "ak7654321"])
def test_passports_are_redacted(passport):
    result = scrub(f"passport {passport} for referral abroad")
    assert passport not in result.text
    assert "[PASSPORT]" in result.text


@pytest.mark.parametrize("email", ["grace.akinyi@example.com", "chw_01+test@health.example.co.ke"])
def test_emails_are_redacted(email):
    result = scrub(f"send results to {email} please")
    assert email not in result.text
    assert result.text == "send results to [EMAIL] please"


@pytest.mark.parametrize(
    "dob",
    [
        "12/03/1985",
        "12-3-85",
        "1985-03-12",
        "12 March 1985",
        "3rd of June 1990",
        "March 12, 1985",
        "Sept 4 1979",
    ],
)
def test_dates_of_birth_are_redacted(dob):
    result = scrub(f"She was born on {dob} and has diabetes")
    assert dob not in result.text
    assert "[DATE]" in result.text


def test_dob_with_year_only_after_born_cue():
    result = scrub("Man born in 1962 with high sugar")
    assert "1962" not in result.text


@pytest.mark.parametrize(
    "text,name",
    [
        ("Mr. Otieno has a BP of 160/100", "Otieno"),
        ("Mama Wanjiku says her feet are numb", "Wanjiku"),
        ("my client's name is Grace Akinyi and she is 45", "Grace Akinyi"),
        ("I visited Peter Kamau yesterday", "Peter Kamau"),
        ("should achieng stop taking sugar?", "achieng"),
        ("Jina lake ni Juma Hassan", "Juma Hassan"),
    ],
)
def test_names_are_redacted(text, name):
    result = scrub(text)
    assert name not in result.text
    assert "[NAME]" in result.text


def test_everything_at_once():
    text = (
        "Dr. Jane Mwangi (jane@example.org, 0722 111 222), ID 22334455, "
        "DOB 01/01/1970, asks about foot care."
    )
    result = scrub(text)
    for secret in ["Jane", "Mwangi", "jane@example.org", "0722 111 222", "22334455", "1970"]:
        assert secret not in result.text
    assert result.text.endswith("asks about foot care.")


@pytest.mark.parametrize(
    "question",
    [
        "How should blood pressure be measured in adults?",
        "What is a normal fasting blood glucose level?",
        "Is a reading of 140/90 mmHg high?",
        "What does the WHO HEARTS package say about salt?",
        "Can Type 2 Diabetes be prevented by exercise?",
        "How many minutes of physical activity per week are recommended?",
        "A man aged 54 has HbA1c of 8.5%, what next?",
    ],
)
def test_clinical_questions_are_left_alone(question):
    result = scrub(question)
    assert result.text == question
    assert not result.redacted
