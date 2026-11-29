"""What the shared header shows on every logged-in page, and when its rat races."""

from dataclasses import dataclass

from app.models import Application, User
from app.services.rats import RATS, Rat, get_rat
from app.services.stats import count_sent, was_sent


@dataclass(frozen=True)
class HeaderData:
    """Everything templates/components/app_header.html needs. Routes pass it to the page as `header`.

    Attributes:
        username: the name shown in big type.
        rat_image: the picture of the rat the user picked on Name Your Rat, as a path inside app/static,
            for url_for('static', filename=...). The race track's car uses it too.
        rat_key: the key of the user's rat, e.g. "classic", so the Social tab's lineup can put it in front.
        rats: every rat in the game, in picker order, for the lineup in the header on the Social tab.
        sent_count: the number shown beside the rat: every application the user has ever sent.
    """

    username: str
    rat_image: str
    rat_key: str
    rats: tuple[Rat, ...]
    sent_count: int


def get_header_data(user: User) -> HeaderData:
    """Build the header for this user."""
    rat = get_rat(user.rat)  # anyone who hasn't picked a rat gets the default one
    return HeaderData(
        username=user.username,
        rat_image=rat.image,
        rat_key=rat.key,
        rats=RATS,
        sent_count=count_sent(user),
    )


def starts_race(sent_before: bool, application: Application) -> bool:
    """Say whether a save should play the racing rat: only when it marks the application as sent for the first time.

    That happens when it leaves "To apply", from the Add popup, the status menu or the edit page.
    Later changes, like Applied to Interviewing, or an offer or rejection, don't race again.

    sent_before: was_sent(application) from before the save.
    """
    return not sent_before and was_sent(application)
