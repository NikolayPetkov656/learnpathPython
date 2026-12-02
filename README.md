# LearnPath

LearnPath is a Django web application for organizing certain learning goals from users into roadmaps, managing learning steps, and collecting reusable educational resources.

Visitors can register, log in and log out. Roadmaps, steps, and resources are still shared: all visitors work with the same data.

## Features

### Accounts

- Register with a username, email address and password. You are logged in right away.
- Log in and log out. After logging in you return to the page you were trying to open.
- Visitors see Log in and Register links; logged-in users see their name and a Log out button.
- Success messages are shown after registering and logging in.
- Every user has a profile with a profile picture, learning goal and short bio.
- Public profile pages at `/accounts/users/<username>/`; only you can edit your own profile.
- Edit your first and last name and profile details. The username is shown but cannot be changed.

### Roadmaps

- Create, view, edit, and delete learning roadmaps.
- Assign beginner, intermediate, or advanced difficulties.
- Search roadmaps by titles and descriptions.
- Filter roadmaps via a filter.
- Sort roadmaps by title, newest first, or oldest first.
- View completion progress calculated from added learning steps.

### Learning steps

- Create steps belonging to a roadmap.
- Set the position of each step.
- View and edit learning instructions.
- Mark steps as completed or incomplete.
- Attach multiple learning resources.
- View a step's linked resources.
- Delete steps through a confirmation page.

### Resource library

- Create, view, edit, and delete learning resources.
- Store a title, URL, resource type, and optional description.
- View the steps associated with a resource.
- Open learning links in a separate browser tab.

### Dashboard and interface

- View roadmap, resource, completed-step, and remaining-step counts.
- View overall completion progress.
- Access recently created roadmaps and pending steps.
- Navigate through a shared header and footer.
- Access a page-not-found preview through the footer.
- Use responsive Bootstrap styling.

## Technologies

- Python 3.14
- Django 6.1.2
- PostgreSQL (with a SQLite fallback for quick local runs)
- psycopg 3 and python-dotenv
- Pillow (profile picture uploads)
- Django Template Language
- Bootstrap 5.3.3
- Git and GitHub

The exact Python package versions are listed in `requirements.txt`.

## Project structure

```text
learnpathPython/
├── config/                  # Project settings and root URL configuration
├── accounts/                # Custom user, profile, auth and profile views
│   ├── migrations/
│   └── tests/
├── roadmaps/                # Roadmap model, forms, views, and dashboard
│   ├── migrations/
│   └── templatetags/        # Custom completion-label filter
├── steps/                   # Learning-step model, form, and views
│   └── migrations/
├── resources/               # Resource model, form, and views
│   └── migrations/
├── templates/
│   ├── partials/            # Shared navigation, footer, and form rendering
│   ├── roadmaps/
│   ├── steps/
│   ├── resources/
│   ├── base.html
│   ├── dashboard.html
│   └── 404.html
├── .gitignore
├── manage.py
├── requirements.txt
└── README.md
```

## Database design

### User

`User` extends Django's `AbstractUser` (`AUTH_USER_MODEL = "accounts.User"`) and makes the email address required and unique. Emails are stored trimmed and in lowercase, so two addresses that differ only in letter case count as the same address.

### Profile

`Profile` is linked one-to-one to `User` and is created automatically when a user is created (a data migration also adds profiles for users that existed before). It stores the avatar, a short bio and the current learning goal. Deleting a user deletes their profile.

### Roadmap

Stores a learning path with:

- Title
- Description
- Difficulty
- Creation timestamp

Completion counts and progress are calculated in % from the roadmap's steps rather than stored separately.

### Step

Stores a learning activity with:

- Parent roadmap
- Title
- Description
- Position
- Completion status
- Linked resources
- Creation timestamp

### Resource

Stores learning material with:

- Title
- Website address
- Resource type
- Optional description
- Creation timestamp

### Relationships

- Roadmap to Step: one-to-many. Each step belongs to one roadmap, and a roadmap can contain multiple steps.
- Step to Resource: many-to-many. A step can use multiple resources, and a resource can support multiple steps.

### Deletion behavior

- Deleting a roadmap also deletes its steps.
- Deleting a step does not delete its roadmap or resource records.
- Deleting a resource removes its associations with steps without deleting those steps.
- Delete operations require confirmation through a POST form.

## Installation and startup

Requirements: Python 3.14 and PostgreSQL.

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
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/` in a browser.

To use the admin site at `http://127.0.0.1:8000/admin/`, create an administrator first:

```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

### Running without PostgreSQL

Leave `DB_NAME` empty in `.env` and Django uses a local `db.sqlite3` file instead. This is only meant for quick local runs.

If you already have a `db.sqlite3` file from before the custom user model was added, delete or rename it. Django cannot switch an existing database to a different user model, and `migrate` stops with `InconsistentMigrationHistory`.

## Environment variables

All values are read from `.env` (copied from `.env.example`) or from the real environment.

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

## Configuration

- Database: PostgreSQL, or SQLite when `DB_NAME` is empty.
- Uploaded profile pictures are stored in the `media/` folder (ignored by Git) and served by Django while `DEBUG=True`.
- External API keys: none are required.
- Authentication: registration, login and logout use Django's session authentication. Logging out requires a POST request.
- Admin access: not required for creating or managing application objects.

### Styling dependency

Bootstrap CSS is loaded from a public CDN. Internet access is needed to load that stylesheet.

The application does not require an external API. Its pages and forms remain functional without the Bootstrap stylesheet, but the intended styling will not be available.

### Security of the configuration

The secret key and database credentials are never stored in the repository. They are read from `.env`, which is ignored by Git. Only `.env.example` with placeholder values is committed.

## Starting with an empty database

The application does not require preloaded records.

Use the navigation links to create data:

1. Open Roadmaps and select Create roadmap.
2. Enter a title, description, and difficulty.
3. Open Resource library and select Add resource.
4. Enter a title, valid HTTP/HTTPS address, and resource type.
5. Return to the roadmap and open its details.
6. Select Add step.
7. Enter a title, description, and position.
8. Optionally select resources and save.
9. Open the step and select Edit step.
10. Mark it completed and save.
11. Return to the roadmap or dashboard to view updated progress.

Resources are optional when creating a step. They can be added later by editing the step.

If the resource list is empty, create resources through the Resource library first.

## Validation

Examples of implemented validation include:

- Roadmap and step titles must contain at least 3 characters.
- Resource titles must contain at least 3 characters.
- Roadmap and step descriptions must contain at least 10 characters.
- Step positions must be whole numbers starting from 1.
- Resource addresses must be valid HTTP or HTTPS URLs.
- Usernames must be unique, and email addresses must be unique ignoring letter case.
- The two password fields must match, and passwords must pass Django's password validators.
- Profile pictures must be JPG, PNG or WebP images up to 2 MB.
- A profile's username cannot be changed (disabled form field), even if the form is tampered with.
- Difficulty and resource type must use the available choices.
- Required fields cannot be omitted.
- A saved step's parent roadmap cannot be changed through its edit form.

Forms display customized labels, help text, placeholders, and validation messages.

Creation timestamps are not exposed as editable fields.

## Templates

The project uses:

- A shared base template.
- Template inheritance.
- Reusable navigation, footer, and form partials.
- Built-in template filters, including `date`, `truncatewords`, and `linebreaks`.
- A custom `completion_label` filter for readable completion status.

Main page templates:

1. Dashboard
2. Roadmap list
3. Roadmap details
4. Roadmap creation
5. Roadmap editing
6. Roadmap deletion confirmation
7. Step details
8. Step creation
9. Step editing
10. Step deletion confirmation
11. Resource list
12. Resource details
13. Resource creation
14. Resource editing
15. Resource deletion confirmation

(The custom 404 template is additional to these pages. The base template and partials are not included in this count.)

## Custom 404 page

Use the Page-not-found preview link in the footer to view the styled error page during local development.

The preview intentionally returns HTTP status 404, as required.

With `DEBUG=True`, an actual unknown URL normally displays Django's technical 404 page. With debugging disabled and suitable allowed hosts configured, Django uses the custom `404.html` template.

The preview allows the design to be inspected without changing the default local configuration.

## Code organization

- Models define stored data, relationships, and model-level validation.
- Forms define editable fields, presentation, and input validation.
- Views handle requests, object retrieval, and redirects.
- Templates display content.
- Each Django app owns a distinct part of the learning workflow.

Django's class-based views are reused for standard CRUD behavior rather than duplicating request-handling code.

## Scope

LearnPath is a shared local learning workspace, not a multi-user learning platform.

It does not include:

- Personal progress. Data is not owned by individual users yet.
- Certificates.
- Automatic resource scraping.
- Prepopulated learning content.