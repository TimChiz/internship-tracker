"""Tests for what the Friends page shows (issue #60): the shared header, Add friend, the request lists,
the friends list, each person's rat, the buttons' routes and the empty states.

The routes themselves (sending, accepting, declining, removing) are tested in test_friends_page.py.
"""

import unittest

from flask import render_template

from app import create_app, db
from app.models import FriendRequest, User
from app.services.header import get_header_data
from app.services.rats import choose_rat, get_rat


class FriendsPageLayoutTest(unittest.TestCase):
    """GET /friends as different users, checking the HTML it sends back."""

    def setUp(self):
        """A fresh app, an empty in-memory database, a test browser, and four users."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()

        self.klara = self.make_user("klara")
        self.litong = self.make_user("litong")
        self.ahmed = self.make_user("ahmed")
        self.noku = self.make_user("noku")

    def tearDown(self):
        db.session.remove()
        db.engine.dispose()
        self.context.pop()

    def make_user(self, username):
        user = User(email=f"{username}@example.com", password_hash="not-a-real-hash", username=username)
        db.session.add(user)
        db.session.commit()
        return user

    def add_request(self, sender, recipient, status="pending"):
        request = FriendRequest(from_user_id=sender.id, to_user_id=recipient.id, status=status)
        db.session.add(request)
        db.session.commit()
        return request

    def page_as(self, user):
        """The Friends page's HTML, as this user sees it."""
        with self.client.session_transaction() as session:
            session["_user_id"] = str(user.id)
        response = self.client.get("/friends")
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_has_the_shared_header_and_title(self):
        html = self.page_as(self.klara)

        self.assertIn('class="app-header"', html)
        self.assertIn("<title>Rat Race — Friends</title>", html)
        self.assertIn("<h1>Friends</h1>", html)

    def test_add_friend_form_sends_to_the_add_route(self):
        html = self.page_as(self.klara)

        self.assertIn('<form method="post" action="/friends" class="add-friend-form">', html)
        self.assertIn('name="identifier"', html)

    def test_incoming_request_has_accept_and_decline(self):
        request = self.add_request(self.ahmed, self.klara)

        html = self.page_as(self.klara)

        self.assertIn(f'action="/friends/requests/{request.id}/accept"', html)
        self.assertIn(f'action="/friends/requests/{request.id}/delete"', html)
        self.assertIn("Accept ahmed's request", html)

    def test_sent_request_can_be_cancelled(self):
        request = self.add_request(self.klara, self.noku)

        html = self.page_as(self.klara)

        self.assertIn("Cancel your request to noku", html)
        self.assertIn(f'action="/friends/requests/{request.id}/delete"', html)
        self.assertNotIn(f'/friends/requests/{request.id}/accept', html)  # you can't accept your own request

    def test_friends_can_be_unfriended(self):
        self.add_request(self.klara, self.litong, "accepted")

        html = self.page_as(self.klara)

        self.assertIn("Your friends · 1", html)
        self.assertIn(f'action="/friends/{self.litong.id}/remove"', html)
        self.assertIn("Unfriend litong", html)

    def test_each_person_shows_their_own_rat(self):
        choose_rat(self.litong, get_rat("tough"))
        self.add_request(self.klara, self.litong, "accepted")

        html = self.page_as(self.klara)
        friends_section = html.split('id="your-friends-title"', 1)[1]

        self.assertIn("images/rats/tough.png", friends_section)

    def test_empty_states_with_no_friends_or_requests(self):
        html = self.page_as(self.klara)

        self.assertIn("No requests right now.", html)
        self.assertIn("You haven't sent any requests.", html)
        self.assertIn("No friends yet.", html)

    def test_no_leaderboard_until_the_route_sends_one(self):
        html = self.page_as(self.klara)

        self.assertNotIn('class="leaderboard"', html)

    def test_leaderboard_shows_once_the_route_sends_one(self):
        """When #52/#53 pass leaderboard and season_label, the leaderboard (#61) appears with no template change."""
        entry = {"rank": 1, "username": "klara", "rat_image": "images/rats/classic.png",
                 "cheese": 0, "is_you": True, "applications": []}
        with self.app.test_request_context("/friends"):
            html = render_template("friends/index.html", header=get_header_data(self.klara), play_race=False,
                                   friends=[], incoming=[], outgoing=[],
                                   leaderboard=[entry], season_label="2026-27")

        self.assertIn('class="leaderboard"', html)
        self.assertIn("Season 2026-27", html)


if __name__ == "__main__":
    unittest.main()
