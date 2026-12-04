"""Tests for build_leaderboard (issue #52).

Each test gets a fresh in-memory database, so tests never touch
ratrace.sqlite and never affect each other.
"""

import unittest
from datetime import date, datetime

from app import create_app, db
from app.models import Application, FriendRequest, User
from app.services.leaderboard import build_leaderboard

TODAY = date(2026, 12, 2)  # in the 2026-27 season (June 1, 2026 to June 1, 2027)
THIS_SEASON = datetime(2026, 11, 1, 12, 0)
LAST_SEASON = datetime(2026, 5, 31, 23, 59)


class LeaderboardTest(unittest.TestCase):
    def setUp(self):
        """Build a test app with an empty in-memory database and a logged-in "me"."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.context = self.app.app_context()
        self.context.push()
        self.me = self.make_user("me")

    def tearDown(self):
        """Throw the database away after each test."""
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def make_user(self, username: str) -> User:
        """Save a user and return it."""
        user = User(email=f"{username}@example.com", password_hash="not-a-real-hash", username=username)
        db.session.add(user)
        db.session.commit()
        return user

    def make_friend(self, username: str, status: str = "accepted") -> User:
        """Save a user who is my friend (or has a pending request with me) and return it."""
        friend = self.make_user(username)
        db.session.add(FriendRequest(from_user_id=self.me.id, to_user_id=friend.id, status=status))
        db.session.commit()
        return friend

    def send(self, user: User, count: int = 1, applied_at: datetime = THIS_SEASON, status: str = "applied"):
        """Save `count` applications for this user, sent at applied_at."""
        for number in range(count):
            db.session.add(Application(
                user_id=user.id, company=f"Company {number}", role="Intern",
                status=status, applied_at=applied_at,
            ))
        db.session.commit()

    def test_no_friends_gives_just_me_with_zero_cheese_and_rank_1(self):
        board = build_leaderboard(self.me, TODAY)

        self.assertEqual(len(board), 1)
        self.assertEqual(board[0]["username"], "me")
        self.assertEqual(board[0]["cheese"], 0)
        self.assertEqual(board[0]["rank"], 1)
        self.assertTrue(board[0]["is_you"])

    def test_friend_with_no_applications_still_appears(self):
        self.make_friend("litong")

        names = [entry["username"] for entry in build_leaderboard(self.me, TODAY)]

        self.assertIn("litong", names)

    def test_most_cheese_first_then_username_a_to_z(self):
        self.send(self.me, 1)
        self.send(self.make_friend("klara"), 3)
        self.send(self.make_friend("ahmed"), 1)

        names = [entry["username"] for entry in build_leaderboard(self.me, TODAY)]

        # klara has the most; ahmed and me tie on 1, so A to Z.
        self.assertEqual(names, ["klara", "ahmed", "me"])

    def test_ties_share_a_rank(self):
        self.send(self.make_friend("a_rat"), 5)
        self.send(self.make_friend("b_rat"), 3)
        self.send(self.make_friend("c_rat"), 3)
        self.send(self.me, 1)

        ranks = [(entry["cheese"], entry["rank"]) for entry in build_leaderboard(self.me, TODAY)]

        self.assertEqual(ranks, [(5, 1), (3, 2), (3, 2), (1, 4)])

    def test_left_out_pending_strangers_last_season_and_to_do(self):
        self.send(self.make_friend("pending_rat", status="pending"), 2)  # not accepted yet
        self.send(self.make_user("stranger"), 2)  # no request at all
        self.send(self.me, 1, applied_at=LAST_SEASON)  # 23:59 on May 31: last season
        self.send(self.me, 1, applied_at=None, status="to_do")  # never sent

        board = build_leaderboard(self.me, TODAY)

        self.assertEqual([entry["username"] for entry in board], ["me"])
        self.assertEqual(board[0]["cheese"], 0)

    def test_each_application_has_exactly_company_role_and_both_dates(self):
        self.send(self.me, 1)

        application = build_leaderboard(self.me, TODAY)[0]["applications"][0]

        self.assertEqual(set(application), {"company", "role", "applied_on", "applied_at"})
        self.assertEqual(application["applied_on"], "Nov 1, 2026")
        self.assertEqual(application["applied_at"], THIS_SEASON)


if __name__ == "__main__":
    unittest.main()