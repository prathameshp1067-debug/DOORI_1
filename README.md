# DOORI

DOORI is a starter photo-opinion website built with HTML, CSS, JavaScript, Python, Flask, and SQLite.

## Features
- Separate user login and admin login
- User registration
- Photo upload with an opinion (Positive / Negative / Neutral / Needs review) and optional comment
- User suggestions form
- Contact form
- Admin dashboard to review submissions, suggestions, and contact messages
- Admin-only dataset entry form and CSV import

## Run locally
1. Install Python 3.10+.
2. Open a terminal in this folder.
3. Create and activate a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\Scripts\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Set environment variables. Copy `.env.example` to `.env`, then set a strong `SECRET_KEY` and `ADMIN_PASSWORD`.
   - Flask does not load `.env` automatically in this starter. Set variables in your terminal, or install `python-dotenv` and add `from dotenv import load_dotenv; load_dotenv()` near the top of `app.py`.
   - Windows PowerShell example:
     `$env:SECRET_KEY="a-long-random-secret"; $env:ADMIN_USERNAME="admin"; $env:ADMIN_PASSWORD="your-strong-password"`
6. Start: `python app.py`
7. Open `http://127.0.0.1:5000`

User accounts are created at `/register`. User login is `/login`; admin login is `/admin/login`.

## Dataset CSV format
The CSV must have a `label` column. `description` is optional:

```csv
label,description
Sample A,First sample description
Sample B,Second sample description
```

## Important before deployment
- Change the secret key and admin password.
- Turn debug mode off.
- Use HTTPS and a production WSGI server (for example, Waitress on Windows or Gunicorn on Linux).
- Store uploads outside the public web root and add malware/content scanning for public deployments.
- Add rate limiting, email verification, password reset, backups, and a privacy/retention policy.
- This starter's “dataset” stores labels and descriptions, not model-training image datasets. If you need admin image dataset uploads or ML training, the dataset schema and workflow should be extended for that purpose.
