"""Onboarding: the add-a-friend step (issue #84), on the real Social tab.

Two short steps a new user sees, on a copy of the Social tab with hints showing what to click:
1. /welcome/friend-request: a pretend friend request from example_rat waits at the top. ACCEPT goes to step 2.
2. /welcome/add-friend: example_rat is now on their leaderboard, and the real Add friend box glows, so they send
   their first real request. It posts to friends.add, the same route as the Social tab and the Friends page.
   Their own username is shown too, to send to friends.

The pretend request saves nothing: example_rat isn't a real account, and accepting it only opens step 2, where it's
added to the leaderboard on that page only. So it never stays on the leaderboard or in the friends list.
Every step has a Skip the tour link to the tracker.
The joke first application (#63) comes before this: its SOCIAL tab links to /welcome/friend-request.
"""

from flask import Blueprint, render_template
from flask_login import current_user

from app.clock import app_now
from app.routes.auth import username_required
from app.services.deadlines import season_label
from app.services.header import get_header_data
from app.services.leaderboard import build_leaderboard, with_pretend_friend
from app.services.rats import get_rat

onboarding = Blueprint("onboarding", __name__)

EXAMPLE_FRIEND = "example_rat"  # only a name on the page; no account has it
EXAMPLE_FRIEND_RAT = "jazz"  # the rat shown next to the pretend request


def render_social_tour(step, leaderboard):
    """Render one step of the Social tab tour (see the top of this file). step: "request" or "add"."""
    today = app_now().date()
    return render_template(
        "onboarding/social_tour.html",
        step=step,
        header=get_header_data(current_user),
        play_race=False,
        leaderboard=leaderboard,
        season_label=season_label(today),
        example_friend=EXAMPLE_FRIEND,
        example_rat=get_rat(EXAMPLE_FRIEND_RAT),
    )


@onboarding.route("/welcome/friend-request")
@username_required
def friend_request():
    """Step 1: the Social tab with a pretend request from example_rat. ACCEPT is a link, so nothing is saved."""
    return render_social_tour("request", build_leaderboard(current_user, app_now().date()))


@onboarding.route("/welcome/add-friend")
@username_required
def add_friend():
    """Step 2: example_rat is on the leaderboard (on this page only), and the real Add friend box glows."""
    leaderboard = build_leaderboard(current_user, app_now().date())
    example_rat = get_rat(EXAMPLE_FRIEND_RAT)
    return render_social_tour("add", with_pretend_friend(leaderboard, EXAMPLE_FRIEND, example_rat.image))
