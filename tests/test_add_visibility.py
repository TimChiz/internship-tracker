"""Tests for the Application visibility toggles in the Add popup (Share company name, Share role name)."""

import unittest

from flask_login import login_user

from app import create_app, db
from app.models import Application, User


class AddVisibilityTest(unittest.TestCase):
    def setUp(self):
        """A fresh app and database, with one logged-in user who has a username."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})

        # Test-only route that logs a user in, so these tests don't depend on the login form.
        @self.app.route("/test-only-login/<int:user_id>")
        def test_only_login(user_id):
            login_user(db.session.get(User, user_id))
            return "logged in"

        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()

        user = User(email="rat@example.com", password_hash="hash", username="rat_one")
        db.session.add(user)
        db.session.commit()
        self.client.get(f"/test-only-login/{user.id}")

    def tearDown(self):
        db.session.remove()
        db.engine.dispose()
        self.context.pop()

    def test_both_toggles_start_ticked(self):
        html = self.client.get("/applications").get_data(as_text=True)

        self.assertIn('<input type="hidden" name="visibility_form" value="1">', html)
        self.assertIn('<input type="checkbox" name="share_company" checked>', html)
        self.assertIn('<input type="checkbox" name="share_role" checked>', html)

    def test_unticked_role_is_saved_as_hidden(self):
        # An unticked checkbox isn't sent, so only share_company comes with the form
        self.client.post("/applications/new", data={
            "company": "Stripe", "role": "SWE Intern", "status": "to_do",
            "visibility_form": "1", "share_company": "on",
        })

        application = db.session.query(Application).one()
        self.assertTrue(application.share_company)
        self.assertFalse(application.share_role)

    def test_an_error_keeps_what_the_user_picked(self):
        # No company, so the popup shows again with the error and the user's choices
        response = self.client.post("/applications/new", data={
            "company": "", "role": "SWE Intern", "status": "to_do",
            "visibility_form": "1", "share_role": "on",
        })
        html = response.get_data(as_text=True)

        self.assertEqual(response.status_code, 400)
        self.assertIn('name="share_company"', html)
        self.assertNotIn('name="share_company" checked', html)
        self.assertIn('<input type="checkbox" name="share_role" checked>', html)


if __name__ == "__main__":
    unittest.main()
