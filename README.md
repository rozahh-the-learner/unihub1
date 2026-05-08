# UniHub - Final MVP

## Tech stack

- **Python 3.10+ / Flask 3** 
- **SQLAlchemy + SQLite** 
- **Flask-Login** for sessions, **Flask-WTF** for CSRF-protected forms
- **Werkzeug** PBKDF2 password hashing (NFR3)
- **Bootstrap 5** UI

## Quick start (Windows / macOS / Linux)

```powershell
# 1. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1   # PowerShell
# source .venv/bin/activate    # bash

# 2. Install dependencies
pip install -r requirements.txt

# 3. Seed the demo database (creates instance/unihub.db with demo content)
python seed.py

# 4. Run the development server
python run.py
```

Open http://127.0.0.1:5000 in your browser.

## Demo accounts

| Role       | Email                    | Password       |
|------------|--------------------------|----------------|
| Admin      | `admin@unihub.kz`        | `Admin123!`    |
| Organizer  | `organizer@unihub.kz`    | `Organizer123!`|
| Organizer  | `aliya@unihub.kz`        | `Aliya123!`    |
| Student    | `student@unihub.kz`      | `Student123!`  |
| Student    | `aya@unihub.kz`          | `Aya12345!`    |
| Student    | `nurlan@unihub.kz`       | `Nurlan123!`   |



## Project layout

```
app/
  __init__.py        # application factory, blueprint registration
  models.py          # SQLAlchemy models (User, Club, Event, ...)
  forms.py           # WTForms with validation
  utils.py           # role decorator + notification fan-out
  routes/            # blueprints: auth, clubs, events, announcements, admin
  templates/         # Jinja2 templates (Bootstrap UI)
  static/            # CSS
config.py            # Configuration (NFR3 cookie hardening)
run.py               # Dev entry point
seed.py              # Reset + seed demo data
report/              # Final delivery report (LaTeX + compiled PDF)
presentation/        # Final defence deck (PPTX)
```

## Testing the security posture (NFR3)

- Passwords are stored as `pbkdf2:sha256` hashes via Werkzeug (see
  `User.set_password`).
- Role-based access control is enforced by the `role_required` decorator
  (`app/utils.py`). Routes for organizer/admin actions are wrapped accordingly.
- All POST forms include CSRF tokens via Flask-WTF.
- Cookies are `HTTPOnly` and `SameSite=Lax`; flip the env flags
  `SESSION_COOKIE_SECURE=True` and `REMEMBER_COOKIE_SECURE=True` when deploying
  behind HTTPS.

## Performance & scalability notes (NFR1, NFR5)

- Indexed columns on email, event start time, status, club category, and the
  `(user_id, event_id)` registration uniqueness constraint.
- Pagination on every list view (12 items per page) bounds query cost.
- The schema separates clubs / events / registrations / announcements into
  normalised tables - growth from a pilot to hundreds of events does not
  require redesigning the data model.

"# unihub" 
