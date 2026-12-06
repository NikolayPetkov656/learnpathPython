# LearnPath

LearnPath is a Django web application for planning what you want to learn. Learners create roadmaps, break them into ordered steps, attach reusable learning resources, follow each other's roadmaps and review them.

- **Live site:** http://3.69.227.239 (AWS EC2, Frankfurt)
- **Admin site:** `/admin/`
- **REST API:** `/api/`

Built for the SoftUni Django Advanced regular exam.

## Features

### Accounts

- Register with a username, email address and password. You are logged in right away and a welcome email is sent in the background.
- Log in and log out. After logging in you return to the page you were trying to open.
- Every user has a profile with a picture, learning goal and short bio.
- Public profile pages at `/accounts/users/<username>/` that also list the roadmaps the user follows. Only you can edit your own profile.
- The username is shown but cannot be changed (disabled form field).

### Roadmaps

- Create, view, edit and delete learning roadmaps. The creator becomes the owner.
- Beginner, intermediate and advanced difficulty.
- Search by title and description, filter by difficulty and sort by title, newest or oldest. The filter bar is a real Django form (`RoadmapSearchForm`).
- Completion progress is calculated from the roadmap's steps.
- Follow and unfollow a roadmap. The detail page shows the follower count.
- Reviews with a 1 to 5 rating and a comment.

### Learning steps

- Create steps inside a roadmap you own and set their position.
- Mark steps as completed or incomplete.
- Attach several learning resources to a step.
- The parent roadmap of an existing step cannot be changed (disabled form field).

### Resource library

- Create, view, edit and delete learning resources with a title, URL, type and optional description.
- See which steps use a resource.
- Links open in a new tab with `rel="noopener noreferrer"`.

### Reviews

- Logged-in users review a roadmap once (database constraint plus a form check).
- A review can be deleted by its author or by a moderator.

### Dashboard and interface

- Counts of roadmaps, resources, completed and remaining steps, overall progress, recent roadmaps and pending steps.
- Shared navigation, footer and message partials with Bootstrap styling.
- Custom 403, 404 and 500 pages.

## Roles and permissions

| Who | Can do |
| --- | --- |
| Visitor | Read roadmaps, steps, resources, reviews, profiles and the API. Register and log in. |
| Logged-in user | Everything above, plus create roadmaps, steps, resources and reviews, follow roadmaps, edit their own profile. |
| Owner | Edit and delete their own roadmaps, resources and steps (a step is owned through its roadmap). Delete their own reviews. |
| Content Editors group | View and change any roadmap, step and resource. |
| Moderators group | View and delete any roadmap, step, resource and review. |
| Superuser | Everything. |

- Every create, edit, delete and follow view requires login. Edit and delete views check ownership or the model permission on the server (`accounts.permissions.can_manage`), not only in the template.
- Someone without the right gets the custom 403 page.
- The two groups are created by the data migration `accounts/migrations/0004_create_groups.py`. Add a user to a group in `/admin/` under Users.
- Roadmaps and resources created before ownership existed have no owner. Only superusers and the two groups can edit them until an owner is set in the admin.

## Technologies

- Python 3.14
- Django 6.1.2
- Django REST framework 3.18
- Celery 5.7 with Redis as the broker
- PostgreSQL through psycopg 3 (SQLite fallback for quick local runs)
- Pillow (profile pictures), python-dotenv
- gunicorn and nginx on the server
- Django Template Language and Bootstrap 5.3.3 (loaded from a CDN)

The exact package versions are pinned in `requirements.txt`.

## Project structure

```text
learnpathPython/
├── config/                  # Settings, root URLs, Celery app, config tests
├── accounts/                # User, Profile, OwnedModel, auth, permissions, groups
│   ├── migrations/
│   └── tests/
├── roadmaps/                # Roadmap model, forms, views, dashboard, REST API, tasks
│   ├── migrations/
│   └── templatetags/        # can_change and can_delete filters
├── steps/                   # Step model, form and views
├── resources/               # Resource model, form and views
├── reviews/                 # Review model, form and views
├── templates/               # Shared templates, partials and per-app pages
├── deploy/                  # systemd units for the Celery worker and beat
├── .env.example
├── manage.py
├── requirements.txt
└── README.md
```

## Database design

| Model | App | Purpose |
| --- | --- | --- |
| `User` | accounts | Extends `AbstractUser`. Email is required, unique and stored in lowercase. |
| `Profile` | accounts | One-to-one with `User`: avatar, bio, learning goal. Created automatically for every user. |
| `Roadmap` | roadmaps | Title, description, difficulty, owner, followers, creation time. |
| `Step` | steps | Title, description, position, completion flag, roadmap, resources. |
| `Resource` | resources | Title, URL, type, optional description, owner. |
| `Review` | reviews | Rating, comment, author, roadmap. |

`Roadmap` and `Resource` inherit the abstract `OwnedModel`, which adds the nullable `owner` foreign key.

### Relationships

- Many-to-one: `Step` to `Roadmap`, `Review` to `Roadmap`, `Review` to `User` (author), `Roadmap` and `Resource` to `User` (owner).
- Many-to-many: `Step` to `Resource`, and `Roadmap.followers` to `User`.
- One-to-one: `Profile` to `User`.

### Deletion behaviour

- Deleting a roadmap deletes its steps and reviews.
- Deleting a user deletes their profile and reviews. Roadmaps and resources they owned stay, with the owner set to empty.
- Deleting a resource removes it from steps without deleting the steps.
- Delete views ask for confirmation and only accept POST.

## REST API

The API is built with Django REST framework (`roadmaps/serializers.py`, `roadmaps/api_views.py`) and mounted at `/api/`.

| Method | URL | Who | Result |
| --- | --- | --- | --- |
| GET | `/api/roadmaps/` | Anyone | Paginated list (10 per page) |
| GET | `/api/roadmaps/<id>/` | Anyone | One roadmap with its nested steps |
| POST | `/api/roadmaps/` | Logged in | Creates a roadmap owned by you |
| PUT, PATCH | `/api/roadmaps/<id>/` | Owner or change permission | Updates a roadmap |
| DELETE | `/api/roadmaps/<id>/` | Owner or delete permission | Deletes a roadmap |

Each roadmap contains `id`, `title`, `description`, `difficulty`, `owner`, `created_at`, `followers_count`, `progress_percentage` and `steps`. Steps are read-only inside the roadmap.

The browsable API works after you log in on the site. For scripts, session or HTTP basic authentication both work:

```bash
curl http://127.0.0.1:8000/api/roadmaps/
curl -u maria:her-password -X POST http://127.0.0.1:8000/api/roadmaps/ \
  -H "Content-Type: application/json" \
  -d '{"title": "SQL Basics", "description": "Joins, indexes and queries.", "difficulty": "beginner"}'
```

HTTP basic authentication sends the password with every request, so use it only over HTTPS.

## Background tasks

Two Celery tasks run outside the request cycle:

| Task | Trigger | What it does |
| --- | --- | --- |
| `accounts.tasks.send_welcome_email` | Registration | Sends a welcome email. Retries up to 3 times on network errors. |
| `roadmaps.tasks.send_weekly_digest` | Celery beat, Mondays 08:00 UTC | Emails every active user who follows unfinished roadmaps a summary such as "Django Basics: 2 of 5 done". |

If registration cannot reach the broker, the error is logged and the user is still registered.

### Without Redis (default for local runs)

When `REDIS_URL` is empty the tasks run immediately inside the web process (`CELERY_TASK_ALWAYS_EAGER`). No worker is needed. With the default console mail backend the emails appear in the terminal that runs `runserver`. To trigger the digest by hand:

```powershell
.\.venv\Scripts\python.exe manage.py shell -c "from roadmaps.tasks import send_weekly_digest; print(send_weekly_digest())"
```

### With Redis

Set `REDIS_URL=redis://127.0.0.1:6379/0` in `.env`, then start a worker and, for the weekly schedule, beat in two more terminals:

```powershell
.\.venv\Scripts\python.exe -m celery -A config worker -l info --pool=solo
.\.venv\Scripts\python.exe -m celery -A config beat -l info
```

`--pool=solo` is only needed on Windows. On the server the same commands run as systemd services (see Deployment).

### Email

By default emails are printed to the console. Set `SMTP_HOST`, `SMTP_USER` and `SMTP_PASSWORD` to send real mail over SMTP with TLS.

## Installation and startup

Requirements: Python 3.14, and PostgreSQL unless you use the SQLite fallback.

### 1. Clone and install

```powershell
git clone https://github.com/NikolayPetkov656/learnpathPython.git
cd learnpathPython
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Create the PostgreSQL database

```sql
CREATE USER learnpath WITH PASSWORD 'change-me';
CREATE DATABASE learnpath OWNER learnpath;
ALTER USER learnpath CREATEDB;
```

`CREATEDB` lets Django create its temporary test database.

### 3. Configure the environment

```powershell
Copy-Item .env.example .env
```

Open `.env` and set a private `SECRET_KEY` and the database password. A new key can be generated with:

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### 4. Migrate and run

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/`. The superuser can sign in to `http://127.0.0.1:8000/admin/`, where users can be added to the Moderators and Content Editors groups.

### Running without PostgreSQL

Leave `DB_NAME` empty in `.env` and Django uses a local `db.sqlite3` file. If you have a `db.sqlite3` from before the custom user model existed, rename or delete it: Django cannot switch an existing database to a different user model and `migrate` stops with `InconsistentMigrationHistory`.

## Environment variables

Values are read from `.env` (copied from `.env.example`) or from the real environment.

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `SECRET_KEY` | Yes | none | Django secret key. The project refuses to start without it. |
| `DEBUG` | No | `False` | Set `True` for local development. |
| `ALLOWED_HOSTS` | No | `127.0.0.1,localhost` | Comma-separated host names. |
| `CSRF_TRUSTED_ORIGINS` | No | empty | Comma-separated origins, such as `https://example.com`. |
| `DB_NAME` | No | empty | PostgreSQL database name. Empty means SQLite. |
| `DB_USER` | With `DB_NAME` | empty | PostgreSQL user. |
| `DB_PASSWORD` | With `DB_NAME` | empty | PostgreSQL password. |
| `DB_HOST` | No | `127.0.0.1` | PostgreSQL host. |
| `DB_PORT` | No | `5432` | PostgreSQL port. |
| `REDIS_URL` | No | empty | Celery broker. Empty runs tasks inline without a worker. |
| `HTTPS_ENABLED` | No | `False` | `True` turns on HTTPS redirect, secure cookies and HSTS. Use only when the site is served over HTTPS. |
| `SMTP_HOST` | No | empty | SMTP server. Empty prints emails to the console. |
| `SMTP_USER` | No | empty | SMTP login. |
| `SMTP_PASSWORD` | No | empty | SMTP password. |
| `DEFAULT_FROM_EMAIL` | No | `LearnPath <noreply@learnpath.local>` | Sender address of outgoing emails. |

Sample `.env`:

```dotenv
SECRET_KEY=change-me
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=

DB_NAME=learnpath
DB_USER=learnpath
DB_PASSWORD=change-me
DB_HOST=127.0.0.1
DB_PORT=5432

REDIS_URL=

HTTPS_ENABLED=False

SMTP_HOST=
SMTP_USER=
SMTP_PASSWORD=
DEFAULT_FROM_EMAIL=LearnPath <noreply@learnpath.local>
```

The secret key and database credentials are never stored in the repository. `.env` is ignored by Git and only `.env.example` with placeholders is committed.

## Running the tests

```powershell
.\.venv\Scripts\python.exe manage.py test
```

The tests use a temporary database. They cover configuration, models, forms, views, ownership and groups, the error pages, search, the REST API and both Celery tasks.

## Deployment

The live site runs on one AWS EC2 instance (Ubuntu 24.04):

- PostgreSQL and Redis on the same machine.
- gunicorn runs the Django app as a systemd service on `127.0.0.1:8000`.
- nginx serves `/static/` and `/media/` and proxies everything else to gunicorn.
- The Celery worker and beat run as systemd services from `deploy/celery-worker.service` and `deploy/celery-beat.service`.

Settings on the server come from its `.env`, with `DEBUG=False`, the server address in `ALLOWED_HOSTS` and `DB_NAME` set so PostgreSQL is used.

Redeploying after a push:

```bash
cd ~/learnpathPython
git pull
uv pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart gunicorn celery-worker celery-beat
```

First-time Celery setup on the server:

```bash
sudo cp deploy/celery-worker.service deploy/celery-beat.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now celery-worker celery-beat
```

This also needs `REDIS_URL=redis://127.0.0.1:6379/0` in the server `.env`. Welcome emails and the weekly digest then show up in `journalctl -u celery-worker` while the console mail backend is in use.

## Security notes

- Secrets and database credentials come from the environment. `DEBUG` is off unless enabled.
- CSRF protection is active on every form. Logout and all delete actions require POST.
- Ownership and permission checks run on the server for every edit and delete, in the website and in the API.
- Templates keep Django's auto-escaping (no `|safe`), and no raw SQL is used.
- Resource links are validated as web addresses and open with `rel="noopener noreferrer"`.
- Profile pictures must be JPG, PNG or WebP, up to 2 MB, and are checked by Pillow.
- Login redirects only follow safe `next` addresses (Django's `LoginView`).

`manage.py check --deploy` was run with a production-like configuration:

- With `HTTPS_ENABLED=True` and `SMTP_HOST` set, only the optional HSTS include-subdomains and preload warnings remain. They are deliberately not enabled because they are long-lasting commitments.
- The live site is currently served over plain HTTP at an IP address, so `HTTPS_ENABLED` is off there and the checks for HTTPS redirect, secure cookies and HSTS still warn. The console mail backend is also reported as a development-only backend.
- To switch HTTPS on once the site has a certificate, nginx must pass `proxy_set_header X-Forwarded-Proto $scheme;` and `.env` needs `HTTPS_ENABLED=True` and a matching `CSRF_TRUSTED_ORIGINS`.

## Validation

Examples of implemented validation:

- Roadmap, step and resource titles need at least 3 characters. Roadmap and step descriptions need at least 10.
- Step positions are whole numbers from 1. Resource addresses must be valid web addresses.
- Usernames are unique and email addresses are unique ignoring letter case. Passwords go through Django's validators.
- A review needs a rating from 1 to 5 and a comment of at least 10 characters, and one review per user per roadmap.
- The roadmap search query is limited to 100 characters and difficulty and sort must be valid choices.
- Disabled fields: the username on the profile form and the parent roadmap on the step edit form, even if the request is tampered with.
- Required fields cannot be omitted and creation timestamps are never editable.

## Templates

There are 24 page templates (dashboard, roadmaps, steps, resources, reviews, accounts and the 403, 404 and 500 pages), a shared `base.html` and five partials (navigation, footer, messages, authentication links and form fields). A custom template filter pair `can_change` and `can_delete` decides which buttons a user sees.

## Scope

LearnPath is a learning planner, not a course platform. It has no certificates, no automatic resource scraping, no password reset by email and no prepopulated learning content.
