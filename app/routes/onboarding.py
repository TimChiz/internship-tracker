"""Onboarding: what a new user sees after Name Your Rat. They learn the app by using it, not by reading about it.

1. The joke first application (issue #63), on a copy of the Applications page:
   - /welcome: the race starts, then + ADD glows. The Add popup types the joke application in by itself.
   - /welcome/saved: the joke application is in the table, and its status glows. Picking Applied goes on to
   - /welcome/applied: the rat races, the count goes up by one, and the SOCIAL tab glows.
2. The add-a-friend step (issue #84), on a copy of the Social tab, which that SOCIAL tab opens:
   - /welcome/friend-request: a pretend friend request from example_rat waits at the top. ACCEPT goes to step 2.
   - /welcome/add-friend: example_rat is now on their leaderboard, and the real Add friend box glows, so they send
     their first real request. It posts to friends.add, the same route as the Social tab and the Friends page.
     Their own username is shown too, to send to friends.

The pretend parts save nothing. The joke application and example_rat only exist on these pages, so they never stay
in the tracker, count on the leaderboard or show up in the friends list. The only thing saved is the real friend
request the user sends on the last page. Every page can be skipped.
"""

from dataclasses import replace

from flask import Blueprint, render_template, url_for
from flask_login import current_user

from app.clock import app_now
from app.models import Application
from app.routes.applications import STATUS_CHOICES
from app.routes.auth import username_required
from app.services.applications import build_row
from app.services.deadlines import season_label
from app.services.header import get_header_data
from app.services.leaderboard import build_leaderboard, with_pretend_friend
from app.services.rats import get_rat

onboarding = Blueprint("onboarding", __name__)

# The joke application, typed into the Add popup by itself
JOKE_COMPANY = "Mouse Co Soft"
JOKE_ROLE = "Summer CEO intern"
JOKE_LINK = "www.mousecosoft.notrealwebsite"  # shown, never opened: it isn't a real website

# How the popup types it in: one letter at a time, one field after another
TYPING_START_MS = 600  # the pause after the popup opens, before the first letter
TYPING_LETTER_MS = 45  # how long each letter takes
TYPING_PAUSE_MS = 300  # the pause between one field and the next

EXAMPLE_FRIEND = "example_rat"  # only a name on the page; no account has it
EXAMPLE_FRIEND_RAT = "jazz"  # the rat shown next to the pretend request


def joke_row(status):
    """The joke application as a table row, made the same way as a real row so it looks the same.

    It's an Application that is never added to the database, so it can't stay in the tracker or count anywhere.
    """
    application = Application(company=JOKE_COMPANY, role=JOKE_ROLE, url=JOKE_LINK, status=status,
                              is_rolling=True, notes="")
    return build_row(application, app_now().date())


def typing_schedule():
    """When each field of the popup starts typing, so they type one after another.

    Returns the fields, each with its label, text and start time (in milliseconds after the popup opens),
    and the time the last letter appears.
    """
    fields = []
    start_ms = TYPING_START_MS
    for label, text in (("Company", JOKE_COMPANY), ("Role", JOKE_ROLE), ("Link", JOKE_LINK)):
        fields.append({"label": label, "text": text, "start_ms": start_ms})
        start_ms += len(text) * TYPING_LETTER_MS + TYPING_PAUSE_MS
    return fields, start_ms


def render_tour_page(step, header=None, play_race=False, **context):
    """Render one page of the joke application. It's the Applications page, with hints for this step.

    step: "start", "saved" or "applied" (see the top of this file). The header's SOCIAL tab and the
    "Skip the tour" link both open the add-a-friend step, so leaving early still carries on with onboarding.
    """
    return render_template(
        "onboarding/first_application.html",
        step=step,
        header=header or get_header_data(current_user),
        play_race=play_race,
        social_url=url_for("onboarding.friend_request"),
        status_options=STATUS_CHOICES,
        **context,
    )


@onboarding.route("/welcome")
@username_required
def start():
    """Start the race, then show the empty tracker with + ADD glowing. Its popup types the joke application in."""
    fields, typed_by_ms = typing_schedule()
    return render_tour_page(
        "start",
        typed_fields=fields,
        typed_by_ms=typed_by_ms,
        letter_ms=TYPING_LETTER_MS,
    )


@onboarding.route("/welcome/saved")
@username_required
def saved():
    """Show the joke application in the table, as if SAVE had saved it, with its status glowing."""
    return render_tour_page("saved", row=joke_row("to_do"))


@onboarding.route("/welcome/applied")
@username_required
def applied():
    """Show the joke application as Applied: the rat races, the count goes up by one, and SOCIAL glows.

    The extra one is only on this page. The real count, on every other page, never includes the joke.
    """
    header = get_header_data(current_user)
    return render_tour_page(
        "applied",
        header=replace(header, sent_count=header.sent_count + 1),
        play_race=True,
        row=joke_row("applied"),
        # hints in the header (see components/app_header.html)
        count_tip="That's the number of applications you've sent, but it's also the amount of cheese your rat has hihi",
        social_tip="Now click on the SOCIAL tab",
    )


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
