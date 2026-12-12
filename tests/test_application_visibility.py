import unittest

from flask_login import login_user

from app import create_app, db
from app.models import Application, User


class ChangeVisibilityRouteTest(unittest.TestCase):
    def setUp(self):
        """A fresh app and database, two users with usernames, and one application."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})

        # Test-only route that logs a user in, so these tests don't depend on the login form.
        @self.app.route("/test-only-login/<int:user_id>")
        def test_only_login(user_id):
            login_user(db.session.get(User, user_id))
            return "logged in"

        self.context = self.app.app_context()
        self.context.push()
        self.client = self.app.test_client()

        # Usernames set, because every page is @username_required.
        self.owner = User(email="owner@example.com", password_hash="hash", username="owner_rat")
        self.stranger = User(email="stranger@example.com", password_hash="hash", username="stranger_rat")
        db.session.add_all([self.owner, self.stranger])
        db.session.commit()

        application = Application(user_id=self.owner.id, company="Stripe", role="SWE Intern")
        db.session.add(application)
        db.session.commit()
        self.application_id = application.id
        self.url = f"/applications/{self.application_id}/visibility"

    def tearDown(self):
        db.session.remove()
        db.engine.dispose()
        self.context.pop()

    def log_in(self, user):
        self.client.get(f"/test-only-login/{user.id}")

    def saved(self) -> Application:
        """The application as it is in the database now, not an old copy."""
        db.session.expire_all()
        return db.session.get(Application, self.application_id)

    def test_logged_out_goes_to_login(self):
        response = self.client.post(self.url, data={"visibility_form": "1"})

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)
        self.assertTrue(self.saved().share_company)   # nothing changed

    def test_only_role_shared(self):
        self.log_in(self.owner)

        response = self.client.post(self.url, data={"visibility_form": "1", "share_role": "on"})

        self.assertEqual(response.status_code, 302)   # back to the table
        self.assertFalse(self.saved().share_company)
        self.assertTrue(self.saved().share_role)

    def test_show_full_details_shares_both_again(self):
        self.log_in(self.owner)
        self.client.post(self.url, data={"visibility_form": "1"})   # hide everything first

        self.client.post(self.url, data={"visibility_form": "1", "share_all": "on"})

        self.assertTrue(self.saved().share_company)
        self.assertTrue(self.saved().share_role)

    def test_someone_elses_application_gives_404(self):
        self.log_in(self.stranger)

        response = self.client.post(self.url, data={"visibility_form": "1"})

        self.assertEqual(response.status_code, 404)
        self.assertTrue(self.saved().share_company)   # untouched
        self.assertTrue(self.saved().share_role)

    def test_unknown_application_gives_404(self):
        self.log_in(self.owner)

        response = self.client.post("/applications/999/visibility", data={"visibility_form": "1"})

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()