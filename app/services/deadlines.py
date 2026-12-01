from datetime import date, datetime, time, timedelta

from app.constants import SEASON_START_MONTH, TO_APPLY_STATUSES


def get_week_bounds(today: date) -> tuple[datetime, datetime]:
    """Return midnight Monday bounds for the week containing today."""
    # weekday() numbers Monday as 0, so subtracting it reaches this week's Monday.
    monday = today - timedelta(days=today.weekday())
    start = datetime.combine(monday, time.min)
    # The next Monday is the exclusive end of the week.
    end = start + timedelta(days=7)
    return start, end


def season_bounds(today: date) -> tuple[datetime, datetime]:
    """
    Return the application season that today's date falls in.

    Half-open intervals (t is in the season if start <= t < end). this is to that an
    application sent at 23:59 on May 31 still counts for the old season.
    """
    # From June onwards, the season started this year.
    # From January to May, we're still in the season that started last June.
    if today.month >= SEASON_START_MONTH:
        start_year = today.year
    else:
        start_year = today.year - 1

    start = datetime(start_year, SEASON_START_MONTH, 1)
    end = datetime(start_year + 1, SEASON_START_MONTH, 1)
    return start, end


def season_label(today: date) -> str:
    """Return the season's name, e.g. "2026-27" for any day from June 1, 2026 to May 31, 2027."""
    start, end = season_bounds(today)
    # The start year in full, then the last two digits of the end year.
    return f"{start.year}-{str(end.year)[-2:]}"


def format_date(value: date) -> str:
    """Format a date as, for example, ``Oct 19, 2026``."""
    # %b is the locale's abbreviated month name (for example, "Oct").
    return f"{value:%b} {value.day}, {value.year}"


def get_deadline_label(
    deadline: date | None,
    is_rolling: bool,
    status: str,
    today: date,
) -> tuple[str | None, str | None]:
    """Return the deadline label and urgency for an application."""
    # Only statuses listed in the shared "To apply" section get deadline labels.
    if status not in TO_APPLY_STATUSES:
        return None, None

    if deadline is None:
        return ("Rolling", "normal") if is_rolling else (None, None)

    # A zero difference means the deadline is today; negative values are overdue.
    days_left = (deadline - today).days
    if days_left < 0:
        return "Deadline passed", "overdue"
    if days_left == 0:
        return "Due today", "urgent"
    if days_left == 1:
        return "Due tomorrow", "urgent"
    if days_left <= 7:
        return f"{days_left} days left", "soon"
    return f"{days_left} days left", "normal"
