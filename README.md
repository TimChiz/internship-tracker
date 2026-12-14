# Rat Race 🐀

**Rat Race is an internship application tracker for undergraduate students.** It keeps every application in one place, sorts them so you always know what to do next, sends/accepts/cancels friend requests with other users, and compares your application stats with your friends' stats on a leaderboard.


## Contents

1. [Features](#features)
2. [MVPs](#mvps)
3. [How to run it](#how-to-run-it)
4. [How it's built](#how-its-built)
5. [User research](#user-research)
6. [More documentation](#more-documentation)

---

## Features

What a student can do today:

- **Create an account** with an email and password, then **name their rat** and pick what it looks like.
- **Log in and log out.** Every page except log in and sign up needs an account.
- **Add an internship application** with the **+ ADD** form: company, role, link, status, deadline, a rolling-deadline option and notes.
- **See every application in one table**, split into three sections:
  - **To apply:** the most urgent first, with labels like "Due tomorrow" or "5 days left"
  - **Applied:** the most recently sent first
  - **Closed:** offers and rejections, tucked behind "See more"
- **Change an application's status** straight from the table, **edit** any detail, or **delete** it (with a confirmation step).
- **Watch their rat race:** the first time an application is marked as sent, the rat drives a lap in a red car.
- **Send, accept and cancel friend requests**, and unfriend people, from the Social tab or the Friends page.
- **Compare their application stats with their friends** on a leaderboard for the current season, and see which applications their friends have sent.
- **Choose what friends see** of each application: the company, the role, both or neither. Every sent application still counts on the leaderboard.
- **Learn the app on their first visit** with a short tour: a joke first application, then a pretend friend request and their first real one.
- **Switch between day and night mode.**

---

## MVPs

| MVP | Status | What it includes | Details |
| --- | --- | --- | --- |
| **MVP 1** | ✅ Done, tagged [`v1.0-mvp1`](https://github.com/TimChiz/internship-tracker/tree/v1.0-mvp1) | Accounts and Name Your Rat, the Applications table, adding, editing and deleting, the header with the racing rat, error pages | [Complete MVP 1 documentation](docs/MVP%20documentation/complete_mvp1_documentation.md) |
| **MVP 2** | ✅ Done, tagged [`v2.0-mvp2`](https://github.com/TimChiz/internship-tracker/tree/v2.0-mvp2) | Sending, accepting and cancelling friend requests, comparing your application stats with your friends on a leaderboard, friends' applications, the You/Social tabs, 5 more rats, rolling applications first, and adding `https://` to links | [Complete MVP 2 documentation](docs/MVP%20documentation/complete_mvp2_documentation.md) |
| **MVP 3** | ✅ Done, tagged [`v3.0-mvp3`](https://github.com/TimChiz/internship-tracker/tree/v3.0-mvp3) | The final version: choosing what friends see of each application, an onboarding tour for new users, waiting friend requests on the Social tab, running with Docker, fixed package versions, and the tests and a lint check running on GitHub | [Complete MVP 3 documentation](docs/MVP%20documentation/complete_mvp3_documentation.md) |

Each MVP is tested with real students, and their feedback decides what changes in the next one. See [User research](#user-research).

---

## How to run it

You need **Python 3.12 or newer**.

1. **Get the code:**
   ```bash
   git clone https://github.com/TimChiz/internship-tracker.git
   cd internship-tracker
   ```
   To run an MVP exactly as it was tested, also check out its tag, for example `git checkout v2.0-mvp2`. `main` is the final version, MVP 3.

2. **Install the packages:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables (optional):** copy `.env.example` to `.env`. Set `SECRET_KEY` to a random secret before deploying publicly; `DATABASE_URL` defaults to the local SQLite database.

4. **Start the app:**
   ```bash
   python -m flask --app app run
   ```

5. **Open http://127.0.0.1:5000** and create an account. Any email works; nothing is sent.

The database is created automatically the first time, at `instance/ratrace.sqlite`. **If you ran an older version before**, delete or rename that file first: the app doesn't update existing tables, so an old database is missing newer columns and sign-up will fail.

### Run with Docker

With Docker Desktop running, build the image and start the app from the repository root:

```bash
docker build -t rat-race .
docker run --name rat-race --env-file .env -p 5000:5000 -v ratrace_data:/app/instance rat-race
```

Open http://127.0.0.1:5000. The named `ratrace_data` volume keeps the SQLite database when the container is stopped or recreated. Stop the app with **Ctrl+C**; start the same container again with `docker start rat-race`. This uses Flask's development server and is intended for local development, not production.

**To run the tests:**
```bash
python -m unittest discover tests
```

No API keys or accounts with other services are needed. `SECRET_KEY` and `DATABASE_URL` can be set in `.env` or in the process environment. If omitted, the app keeps using the development secret and local SQLite database for backwards-compatible local setup. Never use the development secret on a public website.

---

## How it's built

| Part | What we use |
| --- | --- |
| Language | Python 3 |
| Web framework | Flask |
| Database | SQLite, through Flask-SQLAlchemy |
| Logins | Flask-Login, with passwords stored only as hashes |
| Pages | Jinja templates, HTML and CSS. JavaScript is used only for day/night mode, the show-password buttons and adding `https://` to links |
| Tests | Python's `unittest`, run on GitHub Actions for every pull request, with a `pyflakes` lint check |
| Running it | Python 3.12 with fixed package versions in `requirements.txt`, or Docker |

The project uses layered architecture:

```
app/routes/        Reads the request, calls a service, then shows a page or redirects
app/services/      The rules: checking forms, sorting and grouping, deadline labels, when an application counts as sent
app/repositories/  Database queries
app/models.py      The database tables
```

```
internship-tracker/
├── app/
│   ├── __init__.py      create_app(): builds the app and connects the database and logins
│   ├── models.py        users, applications and friend_requests tables
│   ├── routes/          one file per area: auth, applications, friends, leaderboard, onboarding, errors, home
│   ├── services/        the rules behind each page
│   ├── repositories/    database queries
│   ├── templates/       the pages (Jinja)
│   └── static/          CSS, fonts, images and the rats
├── tests/               unit and page tests
├── docs/                MVP documentation, meeting notes and user research
├── product/             product plans
├── backend_design/      the data model
├── frontend-design/     the design doc and mockups
├── .github/workflows/   ci.yaml: the tests and lint check on GitHub
├── Dockerfile           running the app with Docker
└── requirements.txt     the packages, with fixed versions
```

The [MVP 1](docs/MVP%20documentation/complete_mvp1_documentation.md#3-implementation), [MVP 2](docs/MVP%20documentation/complete_mvp2_documentation.md#3-implementation) and [MVP 3](docs/MVP%20documentation/complete_mvp3_documentation.md#4-implementation) documentation explain every route, table and rule in detail.

---

## User research

We check our ideas with students before building, and test each MVP with them afterwards.

### 1. Idea validation (before building)

- **Form:** https://forms.gle/hszNwaGjgLHs6PLt7 (questions in [`docs/user_research/validation_form.md`](docs/user_research/validation_form.md))
- **Who answered:** 23 students, none from Minerva. Most are undergraduates aged 21–23, in their 3rd year, studying Computer Science or Engineering, and applying for (or planning to apply for) Summer 2027 internships.
- **Responses:** https://docs.google.com/spreadsheets/d/1w9dmnP546l6LCS-Cq4UdViFVbHwxAFJ_bo6OXc6XSaI/edit?usp=sharing
- **What we learned:**
  - **Most students don't really track their applications.** The most common answers were "I keep it in my head" (8) and "I don't track them" (7). Only 3 use a spreadsheet and 1 a tracker app.
  - **Their biggest problem is staying motivated** (3.65 out of 5), then keeping track across many sites (3.30) and not knowing which application to work on first (3.13). Missing deadlines (2.52) and forgetting an application's stage (2.09) mattered less.
  - **They would use the app:** 3.91 out of 5 on average, and 14 of 23 answered 4 or 5.
  - **The most wanted features** were sorting applications by deadline urgency (4.13 out of 5), banners for applications closing soon (4.00) and moving applications through stages (4.00).
  - **The social features were wanted least:** a leaderboard with friends (2.70), sharing your board (2.57) and a shared "gang score" (2.43).
  - **Privacy matters:** 16 of 23 want their applications fully private, and the other 7 would share only their stats (like how many they applied to) with friends they choose.
  - **In their own words,** the most common wish was reminders before deadlines (5 answers), then working well on a phone (3).
- **What we changed because of it:**
  - The Applications table puts **the most urgent applications first**, with labels like "Due tomorrow", because sorting by urgency was the most wanted feature.
  - **The tracker works fully on its own and stays private.** Social features came later (MVP 2), only after MVP 1 testers asked for them, and only friends you accept can see anything. The shared "gang score", rated least useful, was dropped.
  - Because staying motivated was the biggest problem, Rat Race makes progress playful: **your rat races** every time you send an application.

### 2. MVP 1 testing

- **How:** testers used Rat Race on a team member's laptop, in person or on a call, then filled in a feedback form.
- **Form:** https://forms.gle/srAbjsjJYaTDjoQF9 (questions in [`docs/user_research/mvp1_feedback_form.md`](docs/user_research/mvp1_feedback_form.md))
- **Responses:** https://docs.google.com/spreadsheets/d/19TrP4lc6EGUcYgHhIebUCTFnFtLoSi7fhRYGr-BC9zY/edit?usp=sharing
- **What we learned, and what we changed in MVP 2:**
  - Testers wanted **more variety in the rats** to choose from, so MVP 2 adds five new rats.
  - Testers showed interest in competing with friends and making the platform more social, so MVP 2 will have social features including but not limited to a friends leaderboard and seeing the applications your friends have made.
  - Testers did not like that you need to put https when putting the link for the application so MVP 2 will fix that.

### 3. MVP 2 testing

- **How:** testers used the deployed demo (https://rat-race-demo.vercel.app/) in person or online, then filled in a feedback form.
- **Form:** https://forms.gle/NBmvDXqwU3iDNjSP6
- **Responses:** https://docs.google.com/spreadsheets/d/160Jk_GLnKjrCSq0HKR8y9wGcVJk-zyulVvIpYk9R8PA/edit?usp=sharing
- **What we learned, and what we changed in MVP 3** (decided at [meeting 17](docs/meetings/2026-07-12-meeting-17.md)):
  - Testers didn't want friends to see every application they sent, which matched the 16 of 23 students who wanted privacy in the validation form. MVP 3 lets users choose whether friends see the company, the role, both or neither.
  - New users didn't know where to start, or how adding friends worked. MVP 3 adds an onboarding tour where they add a joke application and their first friend.
  - Some testers asked to import applications from a spreadsheet. We left this out, because it would have needed file uploads and many spreadsheet formats in the time left.

---

## More documentation

| Where | What's there |
| --- | --- |
| [`docs/MVP documentation/`](docs/MVP%20documentation/) | Full documentation for each MVP |
| [`docs/user_research/`](docs/user_research/) | Our research and feedback forms |
| [`docs/meetings/`](docs/meetings/) | Notes from every team meeting |
| [`product/`](product/) | The MVP plan and feature plans |
| [`backend_design/data_model.md`](backend_design/data_model.md) | The database design |
| [`frontend-design/design_doc.md`](frontend-design/design_doc.md) | The design doc and mockups |
