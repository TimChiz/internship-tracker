"""Tests for the friends page"""
import unittest

from app import create_app, db
from app.models import FriendRequest, User
from app.repositories.friends import FriendRepository


class FriendsPageTest(unittest.TestCase):
    """GET /friends and the four POST actions."""

    def setUp(self):
        """A fresh app, an empty in-memory database, a test browser, and four users."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.context = self.app.app_context()
        self.context.push()
        # test_client() is a fake browser: client.get(...) and client.post(...)
        # send requests to the app without starting a server.
        self.client = self.app.test_client()

        self.klara = self.make_user("klara")
        self.litong = self.make_user("litong")
        self.ahmed = self.make_user("ahmed")
        self.noku = self.make_user("noku")   # the stranger

    def tearDown(self):
        db.session.remove()
        db.engine.dispose()   # close the test database's connections (no ResourceWarnings)
        self.context.pop()

    def make_user(self, username: str) -> User:
        user = User(
            email=f"{username}@example.com",
            password_hash="not-a-real-hash",
            username=username,
        )
        db.session.add(user)
        db.session.commit()
        return user

    def add_request(self, sender: User, recipient: User, status: str = "pending") -> FriendRequest:
        request = FriendRequest(from_user_id=sender.id, to_user_id=recipient.id, status=status)
        db.session.add(request)
        db.session.commit()
        return request

    def log_in(self, user: User):
        """Log this user in for the following requests.

        Flask-Login remembers who's logged in by putting their id under
        "_user_id" in the session cookie. We set it directly, so these tests
        don't depend on the login form or password checking.
        """
        with self.client.session_transaction() as session:
            session["_user_id"] = str(user.id)

    # --- GET /friends ---

    def test_logged_out_goes_to_login(self):
        response = self.client.get("/friends")

        # 302 = "go to another page"; location = where to.
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_page_shows_friends_and_requests_but_no_emails(self):
        self.add_request(self.klara, self.litong, "accepted") # friend
        self.add_request(self.ahmed, self.klara)  # incoming
        self.add_request(self.klara, self.noku)  # outgoing
        self.log_in(self.klara)

        response = self.client.get("/friends")

        # response.data is the HTML as bytes, hence b"...".
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"litong", response.data)
        self.assertIn(b"ahmed", response.data)
        self.assertIn(b"noku", response.data)
        self.assertNotIn(b"@example.com", response.data) # no emails anywhere

    # --- POST /friends (send a request) ---

    def test_adding_by_username_creates_a_pending_request(self):
        self.log_in(self.klara)

        # follow_redirects=True also loads the page we're redirected to,
        # so the flashed message is in the response.
        response = self.client.post(
            "/friends", data={"identifier": "litong"}, follow_redirects=True
        )

        self.assertIn(b"Request sent to litong", response.data)
        self.assertEqual(len(FriendRepository.outgoing_pending(self.klara.id)), 1)

    def test_adding_by_email_creates_a_pending_request(self):
        self.log_in(self.klara)

        self.client.post("/friends", data={"identifier": "litong@example.com"})

        self.assertEqual(len(FriendRepository.outgoing_pending(self.klara.id)), 1)

    def test_unknown_name_flashes_the_error_and_creates_nothing(self):
        self.log_in(self.klara)

        response = self.client.post(
            "/friends", data={"identifier": "nobody"}, follow_redirects=True
        )

        self.assertIn(b"No rat with that username or email", response.data)
        self.assertEqual(FriendRequest.query.count(), 0)

    # --- accept ---

    def test_the_recipient_can_accept_and_both_see_each_other(self):
        request = self.add_request(self.ahmed, self.klara)
        self.log_in(self.klara)

        response = self.client.post(f"/friends/requests/{request.id}/accept")

        self.assertEqual(response.status_code, 302)   # redirected back to the page
        self.assertEqual(FriendRepository.get_friend_ids(self.klara.id), [self.ahmed.id])
        self.assertEqual(FriendRepository.get_friend_ids(self.ahmed.id), [self.klara.id])

    def test_a_stranger_cannot_accept(self):
        request = self.add_request(self.ahmed, self.klara)
        self.log_in(self.noku)

        response = self.client.post(f"/friends/requests/{request.id}/accept")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(len(FriendRepository.incoming_pending(self.klara.id)), 1)   # untouched

    # --- delete (cancel or decline) ---

    def test_the_recipient_can_decline(self):
        request = self.add_request(self.ahmed, self.klara)
        self.log_in(self.klara)

        self.client.post(f"/friends/requests/{request.id}/delete")

        self.assertEqual(FriendRequest.query.count(), 0)

    def test_a_stranger_cannot_delete(self):
        request = self.add_request(self.ahmed, self.klara)
        self.log_in(self.noku)

        response = self.client.post(f"/friends/requests/{request.id}/delete")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(FriendRequest.query.count(), 1)

    # --- remove ---

    def test_removing_a_friend(self):
        self.add_request(self.klara, self.litong, "accepted")
        self.log_in(self.litong)

        self.client.post(f"/friends/{self.klara.id}/remove")

        self.assertEqual(FriendRepository.get_friend_ids(self.klara.id), [])

    def test_removing_someone_who_is_not_a_friend_gives_404(self):
        self.log_in(self.klara)

        response = self.client.post(f"/friends/{self.noku.id}/remove")

        self.assertEqual(response.status_code, 404)
    
    def test_social_tab_shows_a_waiting_request(self):
        # klara2 asked klara; klara logs in and lands on /applications, not /friends.
        self.add_request(self.ahmed, self.klara)
        self.log_in(self.klara)

        html = self.client.get("/applications").get_data(as_text=True)

        self.assertIn("1 friend request waiting for you", html)


if __name__ == "__main__":
    unittest.main()