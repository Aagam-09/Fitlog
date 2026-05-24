# FitLog v3

Your Personal Health Companion — meal logging, workouts, progress charts, gamification, and social features in one Flask app.

## Project Structure

```
fitlog/
├── app.py                     # Main Flask application
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── templates/
│   ├── base.html              # Authenticated app shell
│   ├── index.html             # Public landing page (/)
│   ├── login.html / register.html
│   ├── home.html / dashboard.html / profile.html
│   ├── stats.html / history.html / plan.html
│   ├── friends.html / challenges.html / community.html / chat.html
├── static/
│   ├── css/
│   │   ├── main.css           # Global CSS variables and shared components
│   │   └── index.css          # Landing page styles
│   └── js/
│       ├── main.js            # Global JS: theme toggle, toast, API helper
│       └── index.js           # Landing page interactions
├── instance/                  # SQLite DB (git-ignored)
└── logs/                      # App logs (git-ignored)
```

## Quick Start

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set SECRET_KEY
python3 app.py
```

Visit http://localhost:5000 — the landing page opens. Sign up to access the app.

## Dark / Light Mode

Theme toggle is on every page. Preference saves to localStorage and to the user profile when logged in. All colors use CSS custom properties in `main.css`.

## Environment Variables

| Variable | Description |
|---|---|
| SECRET_KEY | Flask session secret — change in production |
| MAIL_SERVER / MAIL_PORT / MAIL_USERNAME / MAIL_PASSWORD | Optional email reminders |

## Production Deployment

### Heroku

Create `Procfile`: `web: gunicorn app:app`

```bash
heroku create
heroku config:set SECRET_KEY=your-secret
git push heroku main
```

### VPS (Gunicorn + Nginx)

```bash
gunicorn -w 4 -b 127.0.0.1:5000 app:app
```

Configure Nginx to proxy `/` to port 5000 and serve `/static` directly with long cache headers.

### PythonAnywhere

Upload project, create web app pointing to `app.py`, set environment variables in the WSGI config file.

## Security Checklist (Production)

- Set strong random `SECRET_KEY`
- Enable `SESSION_COOKIE_SECURE = True` and `SESSION_COOKIE_HTTPONLY = True`
- Serve over HTTPS
- Add Flask-WTF CSRF protection
- Never commit `.env`

## Database

SQLite by default. For PostgreSQL, install `psycopg2-binary` and replace the sqlite3 connection strings with SQLAlchemy + `DATABASE_URL` env var. Use Flask-Migrate for schema migrations.
