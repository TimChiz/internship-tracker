"""Onboarding: the add-a-friend step (issue #84).

Two short pages a new user sees after Name Your Rat:
1. /welcome/friend-request: a pretend friend request from example_rat, to show how requests work.
2. /welcome/share-username: a real Add friend form, so they send their first friend request, and their own
   username to share. The form posts to friends.add, the same route as the Friends page.

The pretend request saves nothing: example_rat isn't a real account, and accepting it only moves on to the next
page, so it never shows up on the leaderboard or in the friends list. Both pages can be skipped.
The joke first application (#63) will go before these pages: when it's built, Name Your Rat sends new users
there first, and its last step links to /welcome/friend-request.
"""

from flask import Blueprint, render_template
from flask_login import current_user

from app.routes.auth import username_required
from app.services.rats import get_rat

onboarding = Blueprint("onboarding", __name__)

EXAMPLE_FRIEND = "example_rat"  # only a name on the page; no account has it
EXAMPLE_FRIEND_RAT = "jazz"  # the rat shown next to the pretend request


@onboarding.route("/welcome/friend-request")
@username_required
def friend_request():
    """Show the pretend friend request. Accept and Skip are plain links, so nothing is sent or saved."""
    return render_template(
        "onboarding/friend_request.html",
        example_friend=EXAMPLE_FRIEND,
        example_rat=get_rat(EXAMPLE_FRIEND_RAT),
    )


@onboarding.route("/welcome/share-username")
@username_required
def share_username():
    """Show the Add friend form for the first real request, and the user's own username to share."""
    return render_template(
        "onboarding/share_username.html",
        example_friend=EXAMPLE_FRIEND,
        username=current_user.username,
        rat=get_rat(current_user.rat),
    )
