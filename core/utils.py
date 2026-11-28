"""Misc utilities used across the platform."""
import datetime as dt
import secrets
import string


def generate_code(prefix: str, length: int = 6) -> str:
    """Generate a random human-readable code with a prefix."""
    alphabet = string.ascii_uppercase + string.digits
    body = "".join(secrets.choice(alphabet) for _ in range(length))
    return f"{prefix}-{body}"


def fiscal_year_start(today: dt.date | None = None) -> dt.date:
    """Indian fiscal year starts on April 1."""
    today = today or dt.date.today()
    if today.month < 4:
        return dt.date(today.year - 1, 4, 1)
    return dt.date(today.year, 4, 1)


def month_range(date: dt.date | None = None):
    """Return (first_day, last_day) of the month containing `date`."""
    date = date or dt.date.today()
    first = date.replace(day=1)
    if date.month == 12:
        last = date.replace(day=31)
    else:
        last = date.replace(month=date.month + 1, day=1) - dt.timedelta(days=1)
    return first, last


def inr(amount: float) -> str:
    """Format a number using the Indian numbering system (lakh / crore)."""
    negative = amount < 0
    amount = abs(round(amount))
    s = str(amount)
    if len(s) <= 3:
        out = s
    else:
        out = s[-3:]
        rest = s[:-3]
        while len(rest) > 2:
            out = rest[-2:] + "," + out
            rest = rest[:-2]
        if rest:
            out = rest + "," + out
    return ("-" if negative else "") + "₹" + out


def safe_div(numerator, denominator):
    try:
        return numerator / denominator
    except (TypeError, ZeroDivisionError):
        return 0
