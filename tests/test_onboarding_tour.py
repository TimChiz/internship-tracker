"""Tests for the onboarding tour's joke first application (issue #63).

The animations are CSS, so they aren't tested here. These check the pages, the order they come in,
and that the joke application is never saved.
"""

import re
import unittest
from datetime import datetime

from flask_login import login_user

from app import create_app, db
from app.models import Application, User
from app.services.auth import claim_username, register_user


def between(html, start, end):
    """The part of the page after the first `start` and before the next `end`."""
    return html.split(start, 1)[1].split(end, 1)[0]


class TourTestCase(unittest.TestCase):
    """A test app with an empty database and one logged-in user who has named their rat."""

    def setUp(self):
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})

        @self.app.route("/test-only-login/<int:user_id>")
        def test_only_login(user_id):
            login_user(db.session.get(User, user_id))
            return "logged in"

        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()
        self.user = register_user("rat@example.com", "cheese123")
        claim_username(self.user, "rat_one")
        self.client.get(f"/test-only-login/{self.user.id}")

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def page(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200, path)
        return response.get_data(as_text=True)

    def count(self, html):
        return int(between(html, "Applications sent: </span>", "<").strip())


class StartTest(TourTestCase):
    def test_name_your_rat_leads_to_the_tour(self):
        other = register_user("new@example.com", "cheese123")
        self.client.get(f"/test-only-login/{other.id}")
        response = self.client.post("/name-your-rat", data={"username": "new_rat", "rat": "cowboy"})
        self.assertTrue(response.location.endswith("/welcome"))

    def test_race_start_then_add_glows_with_its_hint(self):
        html = self.page("/welcome")
        self.assertIn('class="race-start" aria-hidden="true"', html)
        self.assertEqual(html.count('class="race-start-lights"><span></span><span></span><span></span>'), 1)
        self.assertIn('class="rr-btn tour-glow after-race-start" popovertarget="add-popup">+ ADD</button>', html)
        self.assertIn(">Click here to apply</p>", html)

    def test_popup_types_the_joke_application_letter_by_letter(self):
        popup = between(self.page("/welcome"), 'id="add-popup"', "</form>")
        for text in ("Mouse Co Soft", "Summer CEO intern", "www.mousecosoft.notrealwebsite"):
            with self.subTest(text=text):
                self.assertIn(f'<span class="visually-hidden">{text}</span>', popup)
                letters = re.findall(r'class="typed-letter" style="--i: \d+">(.)</span>', popup.split(text, 1)[1].split("typed-caret", 1)[0])
                self.assertEqual("".join(letters), text)
        self.assertIn("Rolling deadline", popup)
        self.assertIn('<form method="get" action="/welcome/saved" class="tour-save"', popup)
        self.assertIn(">Save an application link to add to your hit list</p>", popup)


class SavedTest(TourTestCase):
    def test_only_applied_can_be_picked_and_it_opens_the_next_page(self):
        menu = between(self.page("/welcome/saved"), '<form method="get" action="/welcome/applied"', "</form>")
        self.assertEqual(menu.count('type="submit"'), 1)
        self.assertIn('type="submit" class="tag tag-applied tour-glow">Applied</button>', menu)
        self.assertEqual(menu.count("disabled"), 5)


class AppliedTest(TourTestCase):
    def test_race_count_and_social_hint(self):
        html = self.page("/welcome/applied")
        self.assertIn("race-track is-racing", html)
        self.assertEqual(self.count(html), 1)
        self.assertIn("amount of cheese your rat has hihi", html)
        self.assertIn('class="tab-link tab-link-social tour-glow" href="/welcome/friend-request"', html)
        self.assertIn("Applied · 1", html)
        self.assertIn("To apply · 0", html)

    def test_count_adds_one_to_real_sent_applications(self):
        db.session.add(Application(user_id=self.user.id, company="Stripe", role="SWE", status="applied", applied_at=datetime(2026, 11, 1)))
        db.session.commit()
        self.assertEqual(self.count(self.page("/welcome/applied")), 2)
        self.assertEqual(self.count(self.page("/applications")), 1)


class NothingSavedTest(TourTestCase):
    def test_going_through_every_page_saves_nothing(self):
        for path in ("/welcome", "/welcome/saved", "/welcome/applied", "/welcome/friend-request", "/welcome/share-username"):
            self.page(path)
        self.assertEqual(db.session.query(Application).count(), 0)
        html = self.page("/applications")
        self.assertEqual(self.count(html), 0)
        self.assertNotIn("Mouse Co Soft", html)

    def test_the_real_pages_have_no_tour_hints(self):
        html = self.page("/applications")
        self.assertIn('class="tab-link tab-link-social" href="/applications#social"', html)
        self.assertNotIn("coach", html)
        self.assertNotIn("first_application.css", html)

class OrderTest(TourTestCase):
    """The joke application comes first, and leads straight into the add-a-friend pages."""

    def link_after(self, html, marker):
        """The first href or action after `marker` in the page."""
        rest = html.split(marker, 1)[1]
        return re.search(r'(?:href|action)="([^"]+)"', rest).group(1)

    def test_every_step_leads_to_the_next(self):
        other = register_user("new@example.com", "cheese123")
        self.client.get(f"/test-only-login/{other.id}")
        path = self.client.post("/name-your-rat", data={"username": "new_rat", "rat": "cowboy"}).location
        visited = [path]
        path = self.link_after(self.page(path), '<form method="get"')  # SAVE
        visited.append(path)
        path = self.link_after(self.page(path), '<form method="get"')  # Applied
        visited.append(path)
        path = self.link_after(self.page(path), "tab-link-social tour-glow")  # the glowing SOCIAL tab
        visited.append(path)
        path = self.link_after(self.page(path), "onboarding-btn")  # Timu's ACCEPT
        visited.append(path)
        self.page(path)
        self.assertEqual(visited, ["/welcome", "/welcome/saved", "/welcome/applied", "/welcome/friend-request", "/welcome/share-username"])


    def test_skip_goes_to_the_friend_step_not_the_tracker(self):
        for path in ("/welcome", "/welcome/saved", "/welcome/applied"):
            with self.subTest(path=path):
                self.assertIn('<p class="tour-skip"><a href="/welcome/friend-request">Skip the tour</a></p>', self.page(path))


if __name__ == "__main__":
    unittest.main()
