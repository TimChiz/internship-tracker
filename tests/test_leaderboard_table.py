"""Tests for the leaderboard table on the Friends page (issue #61).

The leaderboard data comes from build_leaderboard (issue #52), which isn't built yet, so these tests give
the template sample entries in the same shape: rank, username, rat_image, cheese, is_you and applications.
"""

import unittest
from datetime import date

from flask import render_template_string

from app import create_app

RENDER = '{% include "friends/leaderboard.html" %}'


def entry(rank, username, cheese, is_you=False, rat_image="images/rats/classic.png"):
    """One leaderboard entry, as build_leaderboard returns it."""
    return {
        "rank": rank,
        "username": username,
        "rat_image": rat_image,
        "cheese": cheese,
        "is_you": is_you,
        "applications": [{"company": "Stripe", "role": "SWE Intern", "applied_on": date(2026, 11, 20)}] * cheese,
    }


class LeaderboardTableTest(unittest.TestCase):
    """Renders the leaderboard template with sample entries and checks what it shows."""

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})

    def render(self, leaderboard, season_label="2026-27"):
        """The leaderboard's HTML for these entries."""
        with self.app.test_request_context():
            return render_template_string(RENDER, leaderboard=leaderboard, season_label=season_label)

    def rows(self, html):
        """The HTML of each table row in the body, in order."""
        body = html.split("<tbody>")[1].split("</tbody>")[0]
        return body.split("<tr")[1:]

    def test_shows_the_season(self):
        html = self.render([entry(1, "rat_one", 0, is_you=True)])

        self.assertIn("Season 2026-27", html)

    def test_rows_keep_the_order_and_show_rank_name_rat_and_cheese(self):
        html = self.render([
            entry(1, "asap_ahmed", 4, rat_image="images/rats/tough.png"),
            entry(2, "tim_cheese", 3, is_you=True, rat_image="images/rats/classic.png"),
        ])
        first, second = self.rows(html)

        self.assertIn(">1</span>", first)
        self.assertIn("asap_ahmed", first)
        self.assertIn("/static/images/rats/tough.png", first)
        self.assertIn('class="leaderboard-cheese">4</td>', first)
        self.assertIn(">2</span>", second)
        self.assertIn("tim_cheese", second)
        self.assertIn('class="leaderboard-cheese">3</td>', second)

    def test_only_your_row_has_the_you_tag(self):
        html = self.render([entry(1, "asap_ahmed", 4), entry(2, "tim_cheese", 3, is_you=True)])
        friend_row, your_row = self.rows(html)

        self.assertNotIn("YOU", friend_row)
        self.assertNotIn("is-you", friend_row)
        self.assertIn('class="leaderboard-you">YOU</span>', your_row)
        self.assertIn('class="leaderboard-row is-you"', your_row)

    def test_tied_players_share_a_rank_and_its_medal(self):
        """Cheese 5, 3, 3, 1 gives ranks 1, 2, 2, 4: both 2nd places get silver, and 4th gets no medal."""
        html = self.render([
            entry(1, "a_rat", 5), entry(2, "b_rat", 3), entry(2, "c_rat", 3), entry(4, "d_rat", 1, is_you=True),
        ])
        rows = self.rows(html)

        self.assertIn("leaderboard-rank rank-1", rows[0])
        self.assertIn("leaderboard-rank rank-2", rows[1])
        self.assertIn("leaderboard-rank rank-2", rows[2])
        self.assertIn('class="leaderboard-rank">4</span>', rows[3])

    def test_no_friends_shows_just_you_and_a_nudge(self):
        html = self.render([entry(1, "tim_cheese", 0, is_you=True)])

        self.assertEqual(len(self.rows(html)), 1)
        self.assertIn('class="leaderboard-cheese">0</td>', html)
        self.assertIn("Add a friend", html)

    def test_no_nudge_once_you_have_a_friend(self):
        html = self.render([entry(1, "asap_ahmed", 4), entry(2, "tim_cheese", 3, is_you=True)])

        self.assertNotIn("Add a friend", html)

    def test_usernames_are_escaped(self):
        """A username is shown as text, never run as HTML, even though the rules only allow letters, digits and _."""
        html = self.render([entry(1, "<b>bold</b>", 0, is_you=True)])

        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", html)
        self.assertNotIn("<b>bold</b>", html)


if __name__ == "__main__":
    unittest.main()
