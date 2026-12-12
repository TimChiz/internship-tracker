"""The leaderboard on the Friends page (issue #52): you and your accepted friends, ranked by cheese this season."""

from datetime import date

from app.models import User
from app.repositories.applications import ApplicationRepository
from app.repositories.friends import FriendRepository
from app.repositories.users import UserRepository
from app.services.deadlines import format_date, season_bounds
from app.services.rats import get_rat


def build_leaderboard(me: User, today: date) -> list[dict]:
    """Return me and my accepted friends, ranked by cheese (applications sent this season).

    Each entry has rank, username, rat_image, cheese, is_you and applications
    (each with company, role, applied_on and applied_at). friends/leaderboard.html and
    friends/friend_applications.html read these keys.
    """
    start, end = season_bounds(today)
    user_ids = [me.id] + FriendRepository.get_friend_ids(me.id)
    users = UserRepository.get_many(user_ids)

    # Group this season's applications by user. Everyone starts with an empty list,
    # so a friend who sent nothing still shows up with 0 cheese.
    sent_by_user = {user_id: [] for user_id in user_ids}
    for application in ApplicationRepository.sent_between(user_ids, start, end):
        sent_by_user[application.user_id].append({
            "company": application.company,
            "role": application.role,
            "applied_on": format_date(application.applied_at.date()),  # text, e.g. "Nov 1, 2026"
            "applied_at": application.applied_at,  # the real date and time, to sort by
        })

    entries = []
    for user in users:
        entries.append({
            "username": user.username,
            "rat_image": get_rat(user.rat).image,  # anyone who hasn't picked a rat gets the default one
            "cheese": len(sent_by_user[user.id]),  # not stored in the database, counted here
            "is_you": user.id == me.id,
            "applications": sent_by_user[user.id],
        })

    return rank_entries(entries)


def rank_entries(entries: list[dict]) -> list[dict]:
    """Sort the entries and give each one its rank. Returns the same list, sorted.

    Most cheese first; equal cheese goes A to Z by username (ignoring capitals).
    Ranks have ties (1, 2, 2, 4): same cheese as the person above means the same rank,
    otherwise the rank is the position in the list.
    """
    entries.sort(key=lambda entry: (-entry["cheese"], entry["username"].lower()))

    previous = None
    for position, entry in enumerate(entries, start=1):
        if previous is not None and entry["cheese"] == previous["cheese"]:
            entry["rank"] = previous["rank"]
        else:
            entry["rank"] = position
        previous = entry

    return entries


def with_pretend_friend(entries: list[dict], username: str, rat_image: str) -> list[dict]:
    """Return a copy of the leaderboard with a pretend friend added, for onboarding (issue #84).

    The pretend friend has no cheese and no applications. Nothing is saved: it only exists in the returned list.
    """
    pretend = {"username": username, "rat_image": rat_image, "cheese": 0, "is_you": False, "applications": []}
    return rank_entries([dict(entry) for entry in entries] + [pretend])