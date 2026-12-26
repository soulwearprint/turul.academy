"""Age from a birth month and year (the only birth data the app stores) and the checks around it.

Month precision is the best we can do without the day: someone born in March is counted as having
had their birthday on 1 March, so the age is never over-stated by more than a month.
"""
from datetime import date
from typing import Optional

UNDER_13 = 13           # parent_email required (existing rule in account.py)
MIN_BIRTH_YEAR_AGE = 4  # younger than this is a typo, not a pupil
MAX_AGE = 100


def age_on(today: date, birth_year: int, birth_month: int) -> int:
    """Whole years completed on `today`, counting the birthday from the 1st of the birth month."""
    years = today.year - birth_year
    if today.month < birth_month:
        years -= 1
    return years


def validate_birth_date(today: date, birth_year: int, birth_month: int, parent_email: Optional[str]) -> Optional[str]:
    """Return an error message, or None if the birth date (and parent email, when needed) is acceptable."""
    if not 1 <= birth_month <= 12:
        return "birth_month must be between 1 and 12"
    if (birth_year, birth_month) > (today.year, today.month):
        return "birth date is in the future"
    age = age_on(today, birth_year, birth_month)
    if age < MIN_BIRTH_YEAR_AGE or age > MAX_AGE:
        return "birth date is not plausible"
    if age < UNDER_13 and not (parent_email or "").strip():
        return "Parent email required for users under 13 (GDPR compliance)"
    return None
