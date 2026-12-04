"""The leaderboard page (issue #53): you and your accepted friends, ranked by cheese this season."""

from flask import Blueprint, render_template
from flask_login import current_user

from app.clock import app_now
from app.routes.auth import username_required
from app.services.deadlines import season_label
from app.services.leaderboard import build_leaderboard

leaderboard = Blueprint("leaderboard", __name__)


@leaderboard.route("/leaderboard")
@username_required
def index():
    """Show the leaderboard for the season we're in today."""
    today = app_now().date()
    return render_template(
        "friends/leaderboard_page.html",
        leaderboard=build_leaderboard(current_user, today),
        season_label=season_label(today),
    )