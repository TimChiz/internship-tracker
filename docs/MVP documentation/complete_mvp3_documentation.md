# Complete MVP 3 Documentation

**Rat Race MVP 3** is the final version of Rat Race. It is tagged on GitHub as [`v3.0-mvp3`](https://github.com/TimChiz/internship-tracker/tree/v3.0-mvp3).

MVP 3 adds privacy settings, so students choose what their friends can see of each application, and an onboarding tour that teaches new users the app by having them use it. Waiting friend requests now show on the Social tab. It's also easier to run and check: the app runs with Docker, the package versions are fixed, the secret key can come from the environment, and the tests and a lint check run on GitHub for every pull request.


## Contents

1. [What MVP 3 is](#1-what-mvp-3-is)
2. [Why these changes](#2-why-these-changes)
3. [Features](#3-features)
4. [Implementation](#4-implementation)
5. [How to run it](#5-how-to-run-it)
6. [Known limitations](#6-known-limitations)
7. [Who built what](#7-who-built-what)

---

## 1. What MVP 3 is

**Goal:** let students keep some applications private from their friends, and help new users get started without having to read instructions.

**Target users:** the same as MVP 1 and MVP 2, undergraduate students in the US applying for summer internships.

### In and out of MVP 3

| Feature | In MVP 3? |
| --- | --- |
| Choosing whether friends see the company, the role, both or neither when adding an application | ✅ |
| The leaderboard and friends' applications hiding what isn't shared | ✅ |
| An onboarding tour for new users: a joke first application, then adding a friend | ✅ |
| Waiting friend requests shown on the Social tab | ✅ |
| Tests and a lint check run on GitHub for every pull request (CI) | ✅ |
| Running the app with Docker | ✅ |
| Fixed package versions, and the secret key read from the environment | ✅ |
| Importing applications from a spreadsheet | ❌ suggested by testers, left out (see below) |

---

## 2. Why these changes

At our meeting on December 7 ([meeting 17](../meetings/2026-07-12-meeting-17.md)), each of us shared what our testers said about MVP 2. Three ideas came up:

1. **Privacy settings.** Testers didn't want every application they sent to be visible to their friends. This matched the validation form from before MVP 1, where 16 of 23 students said they wanted their applications kept private. MVP 2 showed friends everything, so this was the most important gap.
2. **Onboarding.** New users landed on an empty tracker and an empty Social tab, with nothing telling them what to do first or how adding friends worked.
3. **Importing applications from a spreadsheet,** for students who already track their applications somewhere else.

We chose privacy and onboarding because they were the most important and could be built in the time left. Importing would have needed file uploads and handling many spreadsheet formats, so we left it out.

While testing MVP 3, we found that a friend request only appeared on the Friends page. Nobody lands there after logging in, so the person receiving it never saw it ([#103](https://github.com/TimChiz/internship-tracker/issues/103)). The Social tab now shows waiting requests.

---

## 3. Features

### Choosing what friends see

The **+ ADD** popup has a new **Application visibility** section with two checkboxes, both ticked to start:

- **Share company name**
- **Share role name**

What friends see depends on which boxes are ticked:

| Ticked | What friends see |
| --- | --- |
| Both | The application as before, for example "Stripe - SWE Intern" |
| Only one | The application, with the hidden part shown as "Private", for example "Stripe - Private" |
| Neither | Nothing: the application isn't listed at all |

An application counts as **cheese** either way, so the leaderboard ranks don't change when someone hides an application. Only friends' views change: your own tracker always shows everything.

If the Add form has an error, the boxes keep what the user picked.

### The onboarding tour

After **Name Your Rat**, new users go through a short tour on copies of the real pages, with hints showing what to click next. Nothing in the tour is saved except the real friend request at the end.

**Part 1: the joke first application** (`/welcome`, `/welcome/saved`, `/welcome/applied`)

1. The race starts, then **+ ADD** glows with the hint "Click here to apply".
2. The popup fills itself in, one letter at a time, with a joke application: **Mouse Co Soft**, *Summer CEO intern*, rolling. Then **SAVE** glows with "Click SAVE to add it to your tracker".
3. The joke application is in the table, and its status glows. Only **Applied** can be picked.
4. The rat races, and the count in the header goes up by one. A hint explains that the count is also the rat's cheese, and the **SOCIAL** tab glows.

**Part 2: adding a friend** (`/welcome/friend-request`, `/welcome/add-friend`)

1. The Social tab shows a pretend request at the top: "example_rat wants to be your friend!", with **ACCEPT** glowing.
2. After accepting, example_rat is on the leaderboard, and the real Add friend box glows with a hint that example_rat was only practice. The user sends a request to a real friend, using the same form as the Social tab. Their own username is shown, so they can send it to friends.

Every page has a **Skip the tour** link. Skipping the joke application still goes on to the friend step.

**Nothing pretend is saved.** The joke application and example_rat only exist on the tour pages. They never appear in the tracker, on the leaderboard, in the friends list or in the header count once the tour is over.

The typing and the glow use CSS animations, without JavaScript. For people who ask their device for less motion, the letters appear all at once and nothing pulses.

### Friend requests on the Social tab

Under **Manage Friends**, the Social tab now shows:

- **"1 friend request waiting for you →"** (or "2 friend requests"), linking to the Friends page to accept or decline.
- **"Waiting for klara to accept"** for requests you sent that haven't been answered.

### Tests on GitHub

Every pull request to `main`, and every push to `main`, runs all the tests on GitHub Actions, then a lint check (`pyflakes`) that catches mistakes like unused imports. A pull request shows whether both passed before anyone merges it.

### Running with Docker

The app can now run in Docker, so nobody needs to install Python or the packages to try it. The database is kept in a Docker volume, so accounts and applications are still there after the container is stopped or removed. See [How to run it](#5-how-to-run-it).

### Settings

- **Fixed package versions:** `requirements.txt` lists the exact version of every package (for example `Flask==3.1.3`), so everyone runs the app with the same packages, including Docker and GitHub Actions.
- **The secret key:** Flask uses `SECRET_KEY` to sign the login cookie. The app now reads it from the environment. If it isn't set, it uses a development value, so running the app locally needs no setup.

---

## 4. Implementation

### Tech stack

The same as MVP 1 and MVP 2: Flask, Flask-SQLAlchemy with SQLite, Flask-Login, Jinja templates, HTML and CSS, and Python's `unittest`. There are no new packages, but `requirements.txt` now fixes their versions, and the app needs Python 3.12 or newer. Docker is new, for running the app. The onboarding tour uses no JavaScript: the buttons that move between its steps are plain links and forms.

### How the code is organised

The project uses layered architecture, the same as MVP 1 and MVP 2. The new and changed files are:

| Folder | New or changed in MVP 3 |
| --- | --- |
| `app/routes/` | `onboarding.py` (new: the five tour pages) · `applications.py` (`POST /applications/<id>/visibility`) · `auth.py` (Name Your Rat now opens the tour) |
| `app/services/` | `applications.py` (`read_visibility`, which reads the checkboxes) · `tracker.py` (`update_visibility`) · `leaderboard.py` (hiding private applications, `rank_entries` and `with_pretend_friend`) |
| `app/templates/onboarding/` | `first_application.html` (the joke application) · `social_tour.html` (the Social tab tour) |
| `app/templates/` | `applications/fields.html` (the visibility checkboxes) · `components/app_header.html` (the tour's hints on the count and SOCIAL) · `friends/social_tab.html` (waiting requests) |
| `app/static/css/` | `first_application.css` · `onboarding.css` |
| `app/__init__.py` | reads `SECRET_KEY` from the environment |
| `.github/workflows/` | `ci.yaml` (running the tests and the lint check on GitHub) |
| The repository root | `Dockerfile` and `.dockerignore` (running the app with Docker) · `requirements.txt` (fixed versions) |

`app/constants.py` has `PRIVATE_LABEL = "Private"`, so the word is written in one place.

### Data model

Two new columns on the `applications` table:

| Column | Type | Default | Meaning |
| --- | --- | --- | --- |
| `share_company` | Boolean, not null | `True` | Friends can see the company name |
| `share_role` | Boolean, not null | `True` | Friends can see the role |

No new tables. The tour's joke application is an `Application` object that is never added to the database, and example_rat isn't a user, so neither needs a table.

### New routes

| Route | What it does |
| --- | --- |
| `GET /welcome` | Tour, part 1: the empty tracker, + ADD glowing and the popup filling itself in |
| `GET /welcome/saved` | The joke application in the table, its status glowing |
| `GET /welcome/applied` | The joke application as Applied, the count plus one, SOCIAL glowing |
| `GET /welcome/friend-request` | Tour, part 2: the Social tab with example_rat's pretend request |
| `GET /welcome/add-friend` | example_rat on the leaderboard, the real Add friend box glowing |
| `POST /applications/<id>/visibility` | Change what friends see of one of your applications |

All the tour pages need a logged-in user with a username, like the Applications page.

### Rules worth knowing

- **Cheese counts everything.** `build_leaderboard()` counts every sent application as cheese, whether it's shared or not. It only changes what's listed in `applications`, and counts fully hidden ones in `private_count`.
- **The tour's count is only on that page.** `/welcome/applied` adds one to the header count on that page alone. Every other page counts only real applications.
- **example_rat is added to a copy.** `with_pretend_friend()` copies the real leaderboard and adds example_rat to the copy, ranked with the same rules, so the real leaderboard never changes.

---

## 5. How to run it

You can run it with Python or with Docker.

### With Python

You need Python 3.12 or newer.

1. Get the MVP 3 code:
   ```bash
   git clone https://github.com/TimChiz/internship-tracker.git
   cd internship-tracker
   git checkout v3.0-mvp3
   ```
2. Install the packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the app:
   ```bash
   python -m flask --app app run
   ```
4. Open http://127.0.0.1:5000 and create an account. After naming your rat, the onboarding tour starts.

### With Docker

You need Docker Desktop, open and running. After getting the code (step 1 above), from the `internship-tracker` folder:

```bash
docker build -t rat-race .
docker run --name rat-race -p 5000:5000 -v ratrace_data:/app/instance rat-race
```

Open http://127.0.0.1:5000. Stop the app with **Ctrl+C**, and start it again with `docker start rat-race`. The `ratrace_data` volume keeps the database between runs.

### Notes

No API keys or accounts with other services are needed. To use your own secret key instead of the development one, set the `SECRET_KEY` environment variable before starting the app (with Docker, add `-e SECRET_KEY=...` to `docker run`).

**If you ran MVP 1 or MVP 2 with Python before,** delete `instance/ratrace.sqlite` first. The app doesn't add new columns to an existing table, so an older database is missing `share_company` and `share_role`, and adding an application fails.

To try the privacy settings, you need two accounts that are friends:

1. Sign up as two users, and send and accept a friend request (or use the onboarding tour for the first one).
2. As one user, add an application with **Share role name** unticked and status Applied.
3. As the other user, open the Social tab. The application shows with the role as "Private", and the first user's cheese still counts it.

To run the tests:
```bash
python -m unittest discover tests
```

---

## 6. Known limitations

- **What friends see can't be changed later.** The checkboxes are only in the Add popup. The edit page doesn't have them, and `POST /applications/<id>/visibility` has no page that uses it yet.
- **Made for laptops and desktops.** Rat Race works in a desktop browser. On a phone, some tour hints sit off the side of the table.
- **Not set up for a public website.** Both ways of running it use Flask's development server and a SQLite file, which is fine for one person or a demo, but not for many users at once.

---

## 7. Who built what

| Area | Pull requests |
| --- | --- |
| Privacy settings | `share_company` and `share_role`, `read_visibility`, and the visibility route [#91](https://github.com/TimChiz/internship-tracker/pull/91) (@klarakonkel) · hiding private details on the leaderboard [#99](https://github.com/TimChiz/internship-tracker/pull/99) (@AhmedUsmanKhan) · the checkboxes in the Add popup [#100](https://github.com/TimChiz/internship-tracker/pull/100) (@NokuChimbetete) |
| Onboarding | The joke first application [#97](https://github.com/TimChiz/internship-tracker/pull/97), brought to main in [#102](https://github.com/TimChiz/internship-tracker/pull/102) (@NokuChimbetete) · adding a friend on the Social tab [#92](https://github.com/TimChiz/internship-tracker/pull/92) (@TimChiz) |
| Friend requests | Waiting requests on the Social tab [#104](https://github.com/TimChiz/internship-tracker/pull/104) (@klarakonkel) |
| Running and checking the app | The CI workflow [#86](https://github.com/TimChiz/internship-tracker/pull/86) · Docker [#101](https://github.com/TimChiz/internship-tracker/pull/101) · the secret key from the environment (@litwu1) · fixed package versions, the lint check and removing unused code [#98](https://github.com/TimChiz/internship-tracker/pull/98) (@klarakonkel) |
| Documentation | MVP 2 documentation [#83](https://github.com/TimChiz/internship-tracker/pull/83) and its feedback results [#93](https://github.com/TimChiz/internship-tracker/pull/93) · MVP 3 documentation (@TimChiz) |
