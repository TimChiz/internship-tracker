"""Tests for the leaderboard page, GET /leaderboard (issue #53).

Also checks the privacy rules from issue #90 on the pages that show the leaderboard's
applications, /leaderboard and /friends, not only in the service.
"""
import unittest

from flask_login import login_user

from app import create_app, db
from app.clock import app_now
from app.constants import PRIVATE_LABEL
from app.models import Application, FriendRequest, User
from app.services.auth import claim_username, register_user


class LeaderboardPageTest(unittest.TestCase):
    def setUp(self):
        """Build a test app with an empty database, two users and a test-only login route."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})

        @self.app.route("/test-only-login/<int:user_id>")

        def test_only_login(user_id):
            login_user(db.session.get(User, user_id))
            return "logged in"

        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()

        self.user = register_user("rat@example.com", "cheese123")
        claim_username(self.user, "rat_one")
        self.friend = register_user("friend@example.com", "cheese123")
        claim_username(self.friend, "rat_two")

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def log_in(self):
        """Log the test user in. Flask-Login remembers the user for the rest of the test."""
        self.client.get(f"/test-only-login/{self.user.id}")

    def make_friends(self):
        """Make rat_one and rat_two accepted friends."""
        db.session.add(FriendRequest(from_user_id=self.user.id, to_user_id=self.friend.id, status="accepted"))
        db.session.commit()

    def friend_sends(self, company: str, role: str, share_company: bool = True, share_role: bool = True):
        """Save one application rat_two sent today (so it's always in the current season)."""
        db.session.add(Application(
            user_id=self.friend.id, company=company, role=role,
            status="applied", applied_at=app_now(),
            share_company=share_company, share_role=share_role,
        ))
        db.session.commit()

    def test_logged_out_goes_to_login(self):
        response = self.client.get("/leaderboard")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/login"))

    def test_page_shows_me_and_an_accepted_friend(self):
        self.make_friends()
        self.log_in()

        response = self.client.get("/leaderboard")
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 200)
        self.assertIn("rat_one", html)
        self.assertIn("rat_two", html)

    def test_page_hides_a_stranger(self):
        stranger = register_user("stranger@example.com", "cheese123")
        claim_username(stranger, "rat_three")
        self.make_friends()
        self.log_in()

        html = self.client.get("/leaderboard").get_data(as_text=True)

        self.assertNotIn("rat_three", html)

    def test_friends_application_company_shows(self):
        self.make_friends()
        # sent today, so it's always in the current season
        db.session.add(Application(
            user_id=self.friend.id, company="Stripe", role="SWE Intern",
            status="applied", applied_at=app_now(),
        ))
        db.session.commit()
        self.log_in()

        html = self.client.get("/leaderboard").get_data(as_text=True)

        self.assertIn("Stripe", html)

    # added tests for privacy (issue #90) 

    def test_fully_private_application_is_not_shown(self):
        self.make_friends()
        self.friend_sends("Secret Co", "Secret Role", share_company=False, share_role=False)
        self.log_in()

        html = self.client.get("/leaderboard").get_data(as_text=True)

        self.assertNotIn("Secret Co", html)
        self.assertNotIn("Secret Role", html)

    def test_hidden_company_shows_the_label_next_to_the_role(self):
        self.make_friends()
        self.friend_sends("Secret Co", "SWE Intern", share_company=False)
        self.log_in()

        html = self.client.get("/leaderboard").get_data(as_text=True)

        self.assertNotIn("Secret Co", html)
        self.assertIn(f"{PRIVATE_LABEL} - SWE Intern", html)

    def test_friends_page_also_hides_what_a_friend_did_not_share(self):
        # /friends is the real page that lists friends' applications, so check it too.
        self.make_friends()
        self.friend_sends("Secret Co", "SWE Intern", share_company=False)
        self.friend_sends("Hidden Co", "Hidden Role", share_company=False, share_role=False)
        self.log_in()

        html = self.client.get("/friends").get_data(as_text=True)

        self.assertNotIn("Secret Co", html)
        self.assertNotIn("Hidden Co", html)
        self.assertIn(f"{PRIVATE_LABEL} - SWE Intern", html)

if __name__ == "__main__":
    unittest.main()