"""Tests for what the Friends page shows: the shared header, Add friend, the request lists, the friends list,
each person's rat, the buttons' routes and the empty states (issue #60), and the leaderboard (#61) and
friends' applications (#62) built from real data.

The routes themselves (sending, accepting, declining, removing) are tested in test_friends_page.py,
and the leaderboard's ranking rules in test_leaderboard.py.
"""

import unittest

from app import create_app, db
from app.clock import app_now
from app.models import Application, FriendRequest, User
from app.services.deadlines import season_label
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

    # --- the leaderboard (#61) and friends' applications (#62), with real data from build_leaderboard ---

    def send(self, user, company, role):
        """Save an application this user sent just now, so it counts in this season."""
        db.session.add(Application(user_id=user.id, company=company, role=role,
                                   status="applied", applied_at=app_now()))
        db.session.commit()

    def section(self, html, section_id):
        """The HTML of one section of the page, from its title to the end of the page."""
        return html.split(f'id="{section_id}"', 1)[1]

    def test_leaderboard_ranks_you_and_your_friends_this_season(self):
        self.add_request(self.klara, self.litong, "accepted")
        self.send(self.litong, "Stripe", "SWE Intern")
        self.send(self.litong, "Google", "STEP Intern")
        self.send(self.klara, "Notion", "Product Intern")

        html = self.page_as(self.klara)
        board = self.section(html, "leaderboard-title")

        self.assertIn(f"Season {season_label(app_now().date())}", html)
        self.assertLess(board.index("litong"), board.index("klara"))  # 2 cheese before 1
        self.assertIn('class="leaderboard-you">YOU</span>', board)

    def test_friends_applications_show_what_friends_sent_but_not_yours(self):
        self.add_request(self.klara, self.litong, "accepted")
        self.send(self.litong, "Stripe", "SWE Intern")
        self.send(self.klara, "Secret Co", "My Own Application")

        apps = self.section(self.page_as(self.klara), "friend-applications")

        self.assertIn("Stripe - SWE Intern", apps)
        self.assertNotIn("Secret Co", apps)

    def test_strangers_and_pending_requests_are_left_out(self):
        self.add_request(self.klara, self.ahmed)  # pending, not friends yet
        self.send(self.ahmed, "Meta", "Data Intern")
        self.send(self.noku, "Airbnb", "SWE Intern")  # a stranger

        html = self.page_as(self.klara)
        board = self.section(html, "leaderboard-title")

        self.assertNotIn("Meta - Data Intern", html)
        self.assertNotIn("Airbnb", html)
        self.assertNotIn("noku", board)

    def test_a_chip_shows_one_friends_applications(self):
        self.add_request(self.klara, self.litong, "accepted")
        self.add_request(self.ahmed, self.klara, "accepted")
        self.send(self.litong, "Stripe", "SWE Intern")
        self.send(self.ahmed, "Meta", "Data Intern")

        with self.client.session_transaction() as session:
            session["_user_id"] = str(self.klara.id)
        apps = self.section(self.client.get("/friends?friend=ahmed").get_data(as_text=True), "friend-applications")

        self.assertIn("Meta - Data Intern", apps)
        self.assertNotIn("Stripe", apps)
        self.assertIn('/friends?friend=ahmed#friend-applications" aria-current="true"', apps)

    def test_no_friends_shows_just_you_and_nudges_you_to_add_one(self):
        html = self.page_as(self.klara)

        self.assertIn('class="leaderboard"', html)
        self.assertIn("Add a friend to see who has the most cheese!", html)
        self.assertIn("Add a friend to see what they're applying to.", html)

    # --- the Social tab on the Applications page shows the same leaderboard and friends' applications ---

    def social_tab_as(self, user, query=""):
        """The Social tab's HTML on /applications, as this user sees it."""
        with self.client.session_transaction() as session:
            session["_user_id"] = str(user.id)
        response = self.client.get(f"/applications{query}")
        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True).split('class="social-tab"', 1)[1]

    def test_social_tab_shows_the_real_leaderboard_and_friends_applications(self):
        self.add_request(self.klara, self.litong, "accepted")
        self.send(self.litong, "Stripe", "SWE Intern")

        tab = self.social_tab_as(self.klara)

        self.assertIn(f"Season {season_label(app_now().date())}", tab)
        self.assertIn('class="leaderboard-you">YOU</span>', tab)
        self.assertIn("Stripe - SWE Intern", self.section(tab, "friend-applications"))

    def test_social_tab_chips_stay_on_the_social_tab(self):
        self.add_request(self.klara, self.litong, "accepted")
        self.add_request(self.ahmed, self.klara, "accepted")
        self.send(self.litong, "Stripe", "SWE Intern")
        self.send(self.ahmed, "Meta", "Data Intern")

        apps = self.section(self.social_tab_as(self.klara, "?friend=ahmed"), "friend-applications")

        self.assertIn("Meta - Data Intern", apps)
        self.assertNotIn("Stripe", apps)
        self.assertIn('href="/applications?friend=ahmed#social" aria-current="true"', apps)
        self.assertNotIn("#friend-applications", apps)


if __name__ == "__main__":
    unittest.main()
