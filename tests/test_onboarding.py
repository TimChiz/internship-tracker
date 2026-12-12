"""Tests for the add-a-friend onboarding step (issue #84), on a copy of the Social tab: the pretend request from
example_rat, then the real Add friend box with example_rat on the leaderboard. The pretend request must never save
a friend request or create an account; only the real Add friend form sends one."""

import unittest

from app import create_app, db
from app.models import FriendRequest, User
from app.services.leaderboard import with_pretend_friend


class OnboardingTest(unittest.TestCase):
    """GET the onboarding pages as different users, checking the HTML and that nothing is saved."""

    def setUp(self):
        """A fresh app, an empty in-memory database, a test browser, and one user who has named their rat."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()

        self.user = User(email="tim@example.com", password_hash="not-a-real-hash", username="tim_cheese")
        db.session.add(self.user)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.engine.dispose()
        self.context.pop()

    def log_in(self, user):
        with self.client.session_transaction() as session:
            session["_user_id"] = str(user.id)

    def page(self, path):
        """The page's HTML as the logged-in user, checking it loaded."""
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_tour_is_on_the_social_tab_with_the_shared_header(self):
        self.log_in(self.user)

        html = self.page("/welcome/friend-request")

        self.assertIn('class="app-header"', html)
        self.assertIn('id="social-tour" class="social-tour"', html)
        self.assertIn('class="leaderboard"', html)
        self.assertIn("css/onboarding.css", html)

    def test_step_one_shows_the_pretend_request_and_accept_is_a_link(self):
        self.log_in(self.user)

        html = self.page("/welcome/friend-request")

        self.assertIn("<strong>example_rat</strong> wants to be your friend!", html)
        self.assertIn('href="/welcome/add-friend">ACCEPT</a>', html)
        self.assertIn('<a href="/applications">Skip the tour</a>', html)

    def test_step_two_puts_example_rat_on_the_leaderboard_and_lights_up_add_friend(self):
        self.log_in(self.user)

        html = self.page("/welcome/add-friend")
        board = html.split('id="leaderboard-title"', 1)[1]

        self.assertIn("example_rat", board)
        self.assertIn("they aren't a real rat", html)
        self.assertIn("rr-input tour-glow", html)
        self.assertIn("Your username, to send to friends: <strong>tim_cheese</strong>", html)
        self.assertNotIn("wants to be your friend!", html)  # the request was accepted on step one

    def test_add_friend_form_sends_a_real_request(self):
        """The form posts to the same route as the Social tab, so the first request is a real one."""
        self.log_in(self.user)
        html = self.page("/welcome/add-friend")
        self.assertIn('method="post" action="/friends" class="add-friend-form"', html)

        klara = User(email="klara@example.com", password_hash="not-a-real-hash", username="klara")
        db.session.add(klara)
        db.session.commit()
        response = self.client.post("/friends", data={"identifier": "klara"})

        self.assertTrue(response.location.endswith("/friends"))
        request = db.session.query(FriendRequest).one()
        self.assertEqual((request.from_user_id, request.to_user_id, request.status), (self.user.id, klara.id, "pending"))

    def test_just_viewing_onboarding_saves_nothing(self):
        self.log_in(self.user)

        self.page("/welcome/friend-request")
        self.page("/welcome/add-friend")

        self.assertEqual(db.session.query(FriendRequest).count(), 0)
        self.assertEqual(db.session.query(User).count(), 1)  # no example_rat account was made

    def test_example_rat_is_gone_from_the_real_social_tab(self):
        self.log_in(self.user)
        self.page("/welcome/add-friend")

        html = self.page("/applications")

        self.assertNotIn("example_rat", html)

    def test_logged_out_goes_to_login(self):
        for path in ("/welcome/friend-request", "/welcome/add-friend"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.location.endswith("/login"))

    def test_no_username_yet_goes_to_name_your_rat(self):
        nameless = User(email="new@example.com", password_hash="not-a-real-hash")
        db.session.add(nameless)
        db.session.commit()
        self.log_in(nameless)

        response = self.client.get("/welcome/friend-request")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.location.endswith("/name-your-rat"))


class PretendFriendTest(unittest.TestCase):
    """with_pretend_friend adds example_rat to a copy of the leaderboard, ranked like everyone else."""

    def test_pretend_friend_is_ranked_and_the_original_list_is_unchanged(self):
        me = {"username": "tim_cheese", "rat_image": "images/rats/classic.png", "cheese": 2, "is_you": True,
              "applications": [], "rank": 1}
        board = [me]

        result = with_pretend_friend(board, "example_rat", "images/rats/jazz.png")

        self.assertEqual([(entry["username"], entry["rank"]) for entry in result],
                         [("tim_cheese", 1), ("example_rat", 2)])
        self.assertEqual(len(board), 1)  # the real leaderboard isn't changed

    def test_pretend_friend_ties_with_a_user_who_has_no_cheese(self):
        me = {"username": "zed", "rat_image": "images/rats/classic.png", "cheese": 0, "is_you": True,
              "applications": []}

        result = with_pretend_friend([me], "example_rat", "images/rats/jazz.png")

        self.assertEqual([(entry["username"], entry["rank"]) for entry in result],
                         [("example_rat", 1), ("zed", 1)])


if __name__ == "__main__":
    unittest.main()
