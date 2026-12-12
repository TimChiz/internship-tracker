"""Tests for the add-a-friend onboarding step (issue #84): the pretend request from example_rat, and the page
where the user sends their first real request and sees their own username. The pretend request must never save
a friend request or create an account; only the real form sends one."""

import unittest

from app import create_app, db
from app.models import FriendRequest, User
from app.services.rats import choose_rat, get_rat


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

    def test_pretend_request_comes_from_example_rat(self):
        self.log_in(self.user)

        html = self.page("/welcome/friend-request")

        self.assertIn("<strong>example_rat</strong> wants to be your friend!", html)
        self.assertIn("css/onboarding.css", html)

    def test_accept_and_skip_are_links_not_forms(self):
        """Accepting only moves to the next page, and Skip goes to the tracker. Neither sends a form."""
        self.log_in(self.user)

        html = self.page("/welcome/friend-request")

        self.assertIn('href="/welcome/share-username">ACCEPT</a>', html)
        self.assertIn('<a href="/applications">Skip</a>', html)
        self.assertNotIn("<form", html)

    def test_share_page_shows_your_username_and_rat(self):
        choose_rat(self.user, get_rat("cowboy"))
        self.log_in(self.user)

        html = self.page("/welcome/share-username")

        self.assertIn('<p class="onboarding-username-name">tim_cheese</p>', html)
        self.assertIn("images/rats/cowboy.png", html)
        self.assertIn("example_rat isn't a real rat", html)
        self.assertIn('<a href="/applications">Skip for now</a>', html)

    def test_share_page_form_sends_a_real_request(self):
        """The form posts to the Friends page's add route, so the first request is a real one."""
        self.log_in(self.user)
        html = self.page("/welcome/share-username")
        self.assertIn('method="post" action="/friends"', html)
        self.assertIn('name="identifier"', html)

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
        self.page("/welcome/share-username")

        self.assertEqual(db.session.query(FriendRequest).count(), 0)
        self.assertEqual(db.session.query(User).count(), 1)  # no example_rat account was made

    def test_logged_out_goes_to_login(self):
        for path in ("/welcome/friend-request", "/welcome/share-username"):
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


if __name__ == "__main__":
    unittest.main()
