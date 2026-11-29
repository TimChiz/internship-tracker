from datetime import date, datetime, time, timedelta

from app.constants import SEASON_END, SEASON_START, TO_APPLY_STATUSES


def get_week_bounds(today: date) -> tuple[datetime, datetime]:
    """Return midnight Monday bounds for the week containing today."""
    # weekday() numbers Monday as 0, so subtracting it reaches this week's Monday.
    monday = today - timedelta(days=today.weekday())
    start = datetime.combine(monday, time.min)
    # The next Monday is the exclusive end of the week.
    end = start + timedelta(days=7)
    return start, end


def season_bounds(application_date: date) -> tuple[date, date]:
    """Return the inclusive June 1-to-May 31 season containing a date.

    Dates on June 1 belong to the season beginning that year, while dates
    from January through May belong to the season that began the prior year.
    The returned pair can be compared directly with ``start <= date <= end``.
    """
    start_month, start_day = SEASON_START
    end_month, end_day = SEASON_END

    start_year = (
        application_date.year
        if (application_date.month, application_date.day) >= (start_month, start_day)
        else application_date.year - 1
    )
    return (
        date(start_year, start_month, start_day),
        date(start_year + 1, end_month, end_day),
    )


def season_label(application_date: date) -> str:
    """Return the season name for a date, such as ``2025-26``.

    The label uses the starting year and the final two digits of the ending
    year so it remains easy to read on leaderboards and in headings.
    """
    start, end = season_bounds(application_date)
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
