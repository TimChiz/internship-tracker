"""Tests for friends' applications on the Friends page (issue #62).

These tests give the template sample leaderboard entries in the same shape build_leaderboard (issue #52)
returns: applied_on is text like "Nov 20, 2026", and applied_at is the real date and time.
"""

import unittest
from datetime import date, datetime, time

from flask import render_template_string

from app import create_app
from app.services.deadlines import format_date

RENDER = '{% include "friends/friend_applications.html" %}'


def application(company, role, sent_on):
    """One sent application, as build_leaderboard returns it: the date as text, plus the real date and time."""
    return {"company": company, "role": role, "applied_on": format_date(sent_on),
            "applied_at": datetime.combine(sent_on, time())}


def entry(username, applications=(), is_you=False):
    """One leaderboard entry. Only the fields this list uses matter here."""
    return {
        "rank": 1,
        "username": username,
        "rat_image": "images/rats/classic.png",
        "cheese": len(applications),
        "is_you": is_you,
        "applications": list(applications),
    }


YOU = entry("tim_cheese", [application("Secret", "My Own Application", date(2026, 11, 25))], is_you=True)
AHMED = entry("asap_ahmed", [
    application("Google", "STEP Intern", date(2026, 11, 13)),
    application("Stripe", "SWE Intern", date(2026, 12, 2)),
])
KLARA = entry("klara_konkel", [application("Deloitte", "Consulting Intern", date(2026, 11, 18))])
LITONG = entry("liiitong")  # a friend who hasn't sent anything yet


class FriendApplicationsTest(unittest.TestCase):
    """Renders the friends' applications template with sample entries and checks what it shows."""

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})

    def render(self, leaderboard, friend=None):
        """The section's HTML, as seen at /friends, or at /friends?friend=<friend> after clicking a chip."""
        query = {"friend": friend} if friend else {}
        with self.app.test_request_context("/friends", query_string=query):
            return render_template_string(RENDER, leaderboard=leaderboard)

    def table_rows(self, html):
        """The text of each table body row, in order."""
        body = html.split("<tbody>")[1].split("</tbody>")[0]
        return body.split("<tr>")[1:]

    def test_all_friends_shows_everyones_applications_newest_first(self):
        html = self.render([YOU, AHMED, KLARA, LITONG])
        rows = self.table_rows(html)

        self.assertEqual(len(rows), 3)
        self.assertIn("Stripe - SWE Intern", rows[0])  # Dec 2, newer than every November one
        self.assertIn("Deloitte - Consulting Intern", rows[1])  # Nov 18
        self.assertIn("Google - STEP Intern", rows[2])  # Nov 13
        self.assertIn("klara_konkel", rows[1])

    def test_your_own_applications_are_left_out(self):
        html = self.render([YOU, AHMED])

        self.assertNotIn("My Own Application", html)
        self.assertNotIn('friend=tim_cheese', html)

    def test_shows_the_applied_date_as_month_and_day(self):
        html = self.render([YOU, KLARA])

        self.assertIn('class="friend-applications-date">Nov 18</td>', html)

    def test_every_friend_gets_a_chip_even_without_applications(self):
        html = self.render([YOU, AHMED, KLARA, LITONG])

        self.assertIn('href="/friends#friend-applications" aria-current="true">All friends</a>', html)
        for name in ("asap_ahmed", "klara_konkel", "liiitong"):
            with self.subTest(friend=name):
                self.assertIn(f'href="/friends?friend={name}#friend-applications">{name}</a>', html)

    def test_a_chip_shows_only_that_friends_applications(self):
        html = self.render([YOU, AHMED, KLARA], friend="asap_ahmed")
        rows = self.table_rows(html)

        self.assertEqual(len(rows), 2)
        self.assertNotIn("Deloitte", html)
        self.assertIn('?friend=asap_ahmed#friend-applications" aria-current="true">asap_ahmed</a>', html)
        self.assertNotIn('#friend-applications" aria-current="true">All friends</a>', html)

    def test_a_friend_with_no_applications_gets_a_friendly_message(self):
        html = self.render([YOU, AHMED, LITONG], friend="liiitong")

        self.assertNotIn("<table", html)
        self.assertIn("liiitong hasn't sent any applications this season yet.", html)

    def test_an_unknown_friend_shows_all_friends(self):
        """Someone who isn't your friend (or a typo in the link) can't be picked, so the list shows everyone."""
        html = self.render([YOU, AHMED, KLARA], friend="a_stranger")

        self.assertEqual(len(self.table_rows(html)), 3)
        self.assertIn('aria-current="true">All friends</a>', html)

    def test_no_friends_yet(self):
        html = self.render([YOU])

        self.assertIn("Add a friend to see what they're applying to.", html)
        self.assertNotIn("friend-chip", html)
        self.assertNotIn("<table", html)

    def test_friends_who_havent_sent_anything_yet(self):
        html = self.render([YOU, LITONG])

        self.assertIn("Your friends haven't sent any applications this season yet.", html)
        self.assertIn(">liiitong</a>", html)

    def test_company_and_role_are_escaped(self):
        tricky = entry("asap_ahmed", [application("<b>Evil Co</b>", "Intern", date(2026, 11, 1))])
        html = self.render([YOU, tricky])

        self.assertIn("&lt;b&gt;Evil Co&lt;/b&gt;", html)
        self.assertNotIn("<b>Evil Co</b>", html)


if __name__ == "__main__":
    unittest.main()
