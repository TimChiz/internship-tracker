"""The leaderboard on the Friends page (issue #52): you and your accepted friends, ranked by cheese this season.

Friends only see what each person chose to share (issue #90).
"""

from datetime import date

from app.constants import PRIVATE_LABEL
from app.models import User
from app.repositories.applications import ApplicationRepository
from app.repositories.friends import FriendRepository
from app.repositories.users import UserRepository
from app.services.deadlines import format_date, season_bounds
from app.services.rats import get_rat


def build_leaderboard(me: User, today: date) -> list[dict]:
    """Return me and my accepted friends, ranked by cheese (applications sent this season).

    Each entry has rank, username, rat_image, cheese, private_count, is_you and applications
    (each with company, role, applied_on and applied_at). friends/leaderboard.html and
    friends/friend_applications.html read these keys.

    Privacy (issue #90): cheese counts every sent application. applications only lists the
    ones with share_company or share_role on, and a company or role that isn't shared shows
    as PRIVATE_LABEL. private_count is how many are hidden completely (both switched off).
    """
    start, end = season_bounds(today)
    user_ids = [me.id] + FriendRepository.get_friend_ids(me.id)
    users = UserRepository.get_many(user_ids)

    # Everyone starts at zero, so a friend who sent nothing still shows up with 0 cheese.
    cheese_by_user = {user_id: 0 for user_id in user_ids}
    private_by_user = {user_id: 0 for user_id in user_ids}
    shown_by_user = {user_id: [] for user_id in user_ids}

    entries = []
    for application in ApplicationRepository.sent_between(user_ids, start, end):
        # Every sent application is one cheese, shared or not.
        cheese_by_user[application.user_id] += 1

        if not application.share_company and not application.share_role:
            # Both switched off: count it as private and don't list it at all.
            private_by_user[application.user_id] += 1
        else:
            shown_by_user[application.user_id].append({
                # Only one switched off: keep the row, but swap the hidden part for the label.
                "company": application.company if application.share_company else PRIVATE_LABEL,
                "role": application.role if application.share_role else PRIVATE_LABEL,
                "applied_on": format_date(application.applied_at.date()),  # text, e.g. "Nov 1, 2026"
                "applied_at": application.applied_at,  # the real date and time, to sort by
            })
    for user in users:
        entries.append({
            "username": user.username,
            "rat_image": get_rat(user.rat).image,  # anyone who hasn't picked a rat gets the default one
            "cheese": cheese_by_user[user.id],  # not stored in the database, counted here
            "private_count": private_by_user[user.id],  # sent, but hidden from friends
            "is_you": user.id == me.id,
            "applications": shown_by_user[user.id],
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
    pretend = {"username": username, "rat_image": rat_image, "cheese": 0, "private_count": 0, "is_you": False,
               "applications": []}
    return rank_entries([dict(entry) for entry in entries] + [pretend])