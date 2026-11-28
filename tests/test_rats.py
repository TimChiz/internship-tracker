"""Tests for the rats a user can pick on Name Your Rat (issue #58)."""

import unittest

from app import create_app, db
from app.services.auth import register_user
from app.services.rats import DEFAULT_RAT, RATS, get_rat


class RatsTest(unittest.TestCase):
    """Checks that every rat in RATS can be picked and has a picture the app can show."""

    def setUp(self):
        """Build a test app with an empty database, so pages can be loaded."""
        self.app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def test_keys_are_unique(self):
        """Two rats with the same key would make one of them impossible to pick."""
        keys = [rat.key for rat in RATS]
        self.assertEqual(len(keys), len(set(keys)))

    def test_every_rat_picture_is_served(self):
        """A typo in an image path would show a broken picture in the picker, header and race car."""
        for rat in RATS:
            with self.subTest(rat=rat.key):
                with self.client.get(f"/static/{rat.image}") as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.mimetype, "image/png")

    def test_get_rat_finds_each_rat_by_its_key(self):
        for rat in RATS:
            with self.subTest(rat=rat.key):
                self.assertEqual(get_rat(rat.key), rat)

    def test_new_rats_are_in_the_picker(self):
        """Red, Pink and Chef rat show up on Name Your Rat, each as its own choice."""
        register_user("rat@example.com", "cheese123")
        self.client.post("/login", data={"email": "rat@example.com", "password": "cheese123"})
        html = self.client.get("/name-your-rat").get_data(as_text=True)

        for key, name in (("red", "Red rat"), ("pink", "Pink rat"), ("chef", "Chef rat")):
            with self.subTest(rat=key):
                self.assertIn(f'value="{key}" aria-label="{name}"', html)
                self.assertIn(f"images/rats/{key}.png", html)

    def test_unknown_key_falls_back_to_the_default_rat(self):
        self.assertEqual(get_rat("no-such-rat"), DEFAULT_RAT)


if __name__ == "__main__":
    unittest.main()
