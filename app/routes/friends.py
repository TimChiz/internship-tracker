from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.clock import app_now
from app.routes.auth import username_required
from app.services.errors import NotFoundError
from app.services.header import get_header_data
from app.services.friends import (
    accept_request,
    cancel_or_decline_request,
    get_friends_page,
    remove_friend,
    send_friend_request,
)

friends = Blueprint("friends", __name__)

#GET on /friends shows the friends page
@friends.route("/friends")
@username_required
def index():
    """Show my friends, the requests sent to me, and the requests I sent."""
    page = get_friends_page(current_user)
    return render_template(
        "friends/index.html",
        header=get_header_data(current_user),  # the same header as the Applications page
        play_race=False,  # the racing rat only plays on the Applications page, right after an application is sent
        friends=page["friends"],
        incoming=page["incoming"],
        outgoing=page["outgoing"],
    )


#POST on /friends sends a friend request
@friends.route("/friends", methods=["POST"])
@username_required
def add():
    """Send a friend request to the username or email typed in the form."""
    try:
        message = send_friend_request(
            current_user, request.form.get("identifier", ""), app_now()
        )
    except ValueError as error:
        # e.g. "No rat with that username or email exists."
        message = str(error)
    # Show the message either way: "Request sent to litong", or why it wasn't sent.
    flash(message)
    # Redirect, so refreshing the page doesn't send the form again.
    return redirect(url_for("friends.index"))


@friends.route("/friends/requests/<int:request_id>/accept", methods=["POST"])
@username_required
def accept(request_id):
    """Accept a request someone sent me."""
    try:
        accept_request(current_user, request_id, app_now())
    except NotFoundError:
        # Doesn't exist, or wasn't sent to me. The same 404 either way,
        # so nobody can find out which request ids exist.
        abort(404)
    return redirect(url_for("friends.index"))


@friends.route("/friends/requests/<int:request_id>/delete", methods=["POST"])
@username_required
def cancel_or_decline(request_id):
    """Cancel a request I sent, or decline one sent to me."""
    try:
        cancel_or_decline_request(current_user, request_id)
    except NotFoundError:
        abort(404)
    return redirect(url_for("friends.index"))


@friends.route("/friends/<int:user_id>/remove", methods=["POST"])
@username_required
def remove(user_id):
    """Unfriend someone."""
    try:
        remove_friend(current_user, user_id)
    except NotFoundError:
        abort(404)
    return redirect(url_for("friends.index"))