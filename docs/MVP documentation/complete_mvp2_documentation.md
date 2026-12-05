# Complete MVP 2 Documentation

**Rat Race MVP 2** is tagged on GitHub as [`v2.0-mvp2`](https://github.com/TimChiz/internship-tracker/tree/v2.0-mvp2).

MVP 2 adds friends to Rat Race. Users can send, accept and cancel friend requests, compare how many applications they've sent with their friends on a leaderboard, and see what their friends have applied to. It also adds five rats and changes how the To apply section is sorted.

Everything in MVP 1 still works the same way. This document only covers what changed. For the rest, see the [MVP 1 documentation](complete_mvp1_documentation.md).

## Contents

1. [What MVP 2 is](#1-what-mvp-2-is)
2. [Features](#2-features)
3. [Implementation](#3-implementation)
4. [How to run it](#4-how-to-run-it)
5. [Known limitations](#5-known-limitations)
6. [Who built what](#6-who-built-what)
7. [User testing and feedback](#7-user-testing-and-feedback)

---

## 1. What MVP 2 is

**Goal:** let students add their friends and compare their application stats with them.

**Target users:** the same as MVP 1, undergraduate students in the US applying for summer internships.

### In and out of MVP 2

| Feature | In MVP 2? |
| --- | --- |
| Send a friend request by username or email | ✅ |
| Accept, decline or cancel a request, and unfriend someone | ✅ |
| A leaderboard of you and your friends for the current season | ✅ |
| See which applications your friends have sent | ✅ |
| More rats to pick from | ✅ 7 rats, up from 2 |
| Rolling applications at the top of To apply | ✅ |
| Typing a link without `https://` | ✅ |
| Choosing what friends can see (privacy settings) | ❌ planned for MVP 3 |
| Unit tests in GitHub Actions, and `docker compose up` | ❌ not set up yet |

---

## 2. Features

### The You and Social tabs

The Applications page now has two tabs, switched with the **YOU / SOCIAL** toggle in the header, under the user's rat and count.

- **YOU:** the page from MVP 1, with the race track and the applications table.
- **SOCIAL:** a box to send a friend request, the leaderboard and friends' applications.

Switching tabs only changes the end of the address (`/applications#you` or `/applications#social`), so the page doesn't reload. A refresh keeps you on the same tab, and the back button goes to the last tab.

### Friends (`/friends`)

The **Manage Friends** title on the Social tab opens the Friends page. It has:

- **Add friend:** type a username or email and press **SEND REQUEST**. It shows a message if the person doesn't exist, if it's your own name, if you're already friends, or if a request is already waiting.
- **Requests:** requests sent to you, with **Accept** and **Decline**, and requests you sent, with **Cancel**. Oldest first.
- **Your friends:** everyone who accepted, A to Z, each with their rat and an **Unfriend** button.
- The same leaderboard and friends' applications as the Social tab.

A request goes one way: if A sends one to B, only B can accept it. If B sends A a request back instead, that counts as accepting. Declining, cancelling or unfriending deletes the request, so either person can send a new one later.

### The leaderboard

- Shows you and your accepted friends. Strangers and people with a pending request don't appear.
- Each person has **cheese**: the number of applications they've sent this season. An application counts as sent from the moment it leaves To apply, the same rule as the header count in MVP 1.
- A **season** runs from June 1 to May 31, so the leaderboard starts again every June. The current one is shown at the top, for example "Season 2026-27".
- Most cheese first. People with the same cheese share a rank (1, 2, 2, 4) and are listed A to Z.
- 1st, 2nd and 3rd get gold, silver and bronze boxes, and your own row is marked **YOU**.
- With no friends yet, the leaderboard shows only you and the message "It's just you for now. Add a friend to see who has the most cheese!"

### Friends' applications

- A table of the applications your friends sent this season: friend, company and role, and the date it was sent. Newest first.
- Your own applications aren't in it.
- A chip for each friend shows only that friend's applications. **All friends** shows everyone again. The chips stay on the tab you were on.
- Only applications that have been sent show up. Ones that were never sent stay private.

### Other changes

- **Five new rats:** adventurer, jazz, cowboy, red and pink. Name Your Rat now has 7 to flip through.
- **Rolling applications first:** in To apply, rolling applications now come before the ones with a deadline, because they can close at any time. The order is now rolling, soonest deadline, no deadline, and overdue last.
- **Links without `https://`:** typing `stripe.com/jobs` in the link field saves `https://stripe.com/jobs`. It works whether the link is typed or pasted.

---

## 3. Implementation

### Tech stack

The same as MVP 1. There are no new packages, so `requirements.txt` hasn't changed.

The You/Social toggle and the friend chips use plain links and CSS, without JavaScript. The only new JavaScript is `application_form.js`, which adds `https://` to a link in the browser before the form is sent. The server adds it as well, so the link is saved correctly either way.

### How the code is organised

The project uses layered architecture, the same as MVP 1. The new files are:

| Folder | New in MVP 2 |
| --- | --- |
| `app/routes/` | `friends.py` (the Friends page and its forms), `leaderboard.py` (`/leaderboard`) |
| `app/services/` | `friends.py` (sending, accepting, cancelling and unfriending), `leaderboard.py` (`build_leaderboard`), `urls.py` (adding `https://`) |
| `app/repositories/` | `friends.py` (friend request queries) |
| `app/templates/friends/` | `index.html` (Friends page), `social_tab.html`, `leaderboard.html`, `friend_applications.html`, `leaderboard_page.html` |
| `app/static/css/` | `tabs.css` (the You/Social toggle), `friends.css`, `friends_page.css`, `leaderboard.css`, `friend_applications.css` |

`leaderboard.html` and `friend_applications.html` are used by both the Social tab and the Friends page, so the two always look the same.

`season_bounds()` and `season_label()` were added to `app/services/deadlines.py`.

### Data model

One new table:

| Table | Columns |
| --- | --- |
| `friend_requests` | `id`, `from_user_id`, `to_user_id`, `status` (`pending` or `accepted`), `created_at`, `responded_at` |

The database checks that:

- nobody can send a request to themselves
- there's at most one request from A to B
- the status is `pending` or `accepted`

Two people are friends when there's an accepted request between them, in either direction. There's no separate friends table.

Cheese, ranks and seasons aren't stored. `build_leaderboard()` counts them from the `applications` table each time the page loads.

### New routes

| Route | What it does |
| --- | --- |
| `GET /friends` | The Friends page. `?friend=<username>` filters friends' applications to one friend |
| `POST /friends` | Send a friend request |
| `POST /friends/requests/<id>/accept` | Accept a request sent to you |
| `POST /friends/requests/<id>/delete` | Decline a request sent to you, or cancel one you sent |
| `POST /friends/<user_id>/remove` | Unfriend someone |
| `GET /leaderboard` | A plain page with the leaderboard (see limitations) |

`GET /applications` also takes `?friend=<username>` now, for the chips on the Social tab.

### Rules worth knowing

- **Only the right person can act on a request.** Only the person a request was sent to can accept it. Only the two people in it can decline or cancel it. Anyone else gets a 404, the same as for another user's application.
- **What friends can see.** Friends see your username, rat, cheese, and the company, role and date of each application you sent this season. They never see your notes, links, deadlines, or applications you haven't sent.
- **Seasons use New York time**, like deadlines in MVP 1. An application sent at 23:59 on May 31 counts for the season that's ending.

### Tests

254 tests, all passing at the MVP 2 tag (152 at MVP 1). Run them with `python -m unittest discover tests`. The new tests cover:

- The friend requests table and its database checks
- Sending, accepting, declining, cancelling and unfriending, including every error message
- Who can act on a request
- Seasons and their labels, including the last minute of May 31
- Leaderboard ranks, ties, and that strangers and pending requests are left out
- The Friends page, the Social tab and the friend chips
- Rolling applications sorting first, and adding `https://` to links

---

## 4. How to run it

You need Python 3.10 or newer.

1. Get the MVP 2 code:
   ```bash
   git clone https://github.com/TimChiz/internship-tracker.git
   cd internship-tracker
   git checkout v2.0-mvp2
   ```
2. Install the packages:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the app:
   ```bash
   python -m flask --app app run
   ```
4. Open http://127.0.0.1:5000 and create an account.

To try the friend features, you need at least two accounts:

1. Sign up as one user and send a request to the other's username.
2. Log in as the other user and accept it.
3. Mark an application as Applied. It shows up on the other person's leaderboard and in their friends' applications.

A database from MVP 1 still works: the new `friend_requests` table is added the first time the app starts. A database from before MVP 1 needs to be deleted first (see the MVP 1 documentation).

To run the tests:
```bash
python -m unittest discover tests
```

---

## 5. Known limitations

- **The leaderboard is in two places.** It's on both the Social tab and the Friends page. We still need to decide whether to keep both.
- **`/leaderboard` is a plain test page.** It was built to test the backend. It has no header or styling, and no page links to it.
- **The quick-add route is still there.** The MVP 1 documentation said `POST /applications/quick-add` would be removed in MVP 2. It hasn't been yet, and no page uses it.
- **No privacy settings.** All your friends see every application you've sent this season. The validation form showed that most students want their applications private (16 of 23), so this is planned for MVP 3.
- **The tough rat is still placeholder art.** The chef rat was taken out before merging, to come back in MVP 3.
- **Long usernames on phones.** In the header, a long username can break in the middle of a word on a narrow screen.
- **No CI or Docker yet.** Tests still only run on our own laptops.

---

## 6. Who built what

| Area | Pull requests |
| --- | --- |
| Friend requests | Friend requests table and repository [#56](https://github.com/TimChiz/internship-tracker/pull/56) · friend request services [#64](https://github.com/TimChiz/internship-tracker/pull/64) · first Friends page routes [#70](https://github.com/TimChiz/internship-tracker/pull/70) (@klarakonkel) |
| Leaderboard backend | Season bounds [#66](https://github.com/TimChiz/internship-tracker/pull/66) (@litwu1) · `build_leaderboard` [#77](https://github.com/TimChiz/internship-tracker/pull/77) · `/leaderboard` route [#78](https://github.com/TimChiz/internship-tracker/pull/78) (@AhmedUsmanKhan) |
| Friends page | Friends page [#79](https://github.com/TimChiz/internship-tracker/pull/79) · leaderboard table [#68](https://github.com/TimChiz/internship-tracker/pull/68) · friends' applications [#75](https://github.com/TimChiz/internship-tracker/pull/75) · connecting them to real data [#81](https://github.com/TimChiz/internship-tracker/pull/81) (@TimChiz) |
| You and Social tabs | The toggle and the Social tab [#71](https://github.com/TimChiz/internship-tracker/pull/71) · the toggle under the rat, and the Social tab's real data [#72](https://github.com/TimChiz/internship-tracker/pull/72) (@NokuChimbetete, data by @TimChiz) |
| Rats | Red and pink rats [#65](https://github.com/TimChiz/internship-tracker/pull/65) (@TimChiz) · adventurer, jazz and cowboy rats [#69](https://github.com/TimChiz/internship-tracker/pull/69) (@NokuChimbetete) |
| Applications | Adding `https://` to links [#67](https://github.com/TimChiz/internship-tracker/pull/67) · rolling applications first [#73](https://github.com/TimChiz/internship-tracker/pull/73) (@litwu1) |
| Documentation | README [#76](https://github.com/TimChiz/internship-tracker/pull/76) · MVP 1 documentation [#46](https://github.com/TimChiz/internship-tracker/pull/46) (@TimChiz) |

---

## 7. User testing and feedback

- **Tests:** done in person or online, with the tester using a team member's laptop.
- **Feedback form:** https://forms.gle/NBmvDXqwU3iDNjSP6 ([#82](https://github.com/TimChiz/internship-tracker/issues/82))
- **Results:** to be added once testing is finished.
