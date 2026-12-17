# DOORI — Shopping discovery and recommendation platform

DOORI is a Flask shopping-discovery website. Users can explore the product catalogue, upload a product photo to request community advice, send suggestions and contact the team. Admins have a separate login and can manage products and import product datasets from CSV.

## Features
- Premium responsive storefront inspired by the supplied design reference
- Product categories, search and Explore catalogue
- Admin product management: add/delete products and import CSV
- Featured products on the homepage
- Separate user and admin login routes
- User shopping-advice photo submissions
- Suggestions and Contact Us forms
- Admin inbox and additional labelled-dataset management
- CSRF-protected POST forms and password hashing

## Run locally (Windows)
1. Open CMD in the `DOORI` folder.
2. Create a virtual environment: `py -m venv .venv`
3. Activate it: `.venv\\Scripts\\activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Copy `.env.example` to `.env`, then set `SECRET_KEY`, `ADMIN_USERNAME`, and `ADMIN_PASSWORD` in your environment. This starter does not automatically load `.env`; set variables in CMD/PowerShell or install python-dotenv and load it.
6. Run: `python app.py`
7. Visit `http://127.0.0.1:5000`.

## Admin login setup
Set `ADMIN_USERNAME` and `ADMIN_PASSWORD` before starting the app. On startup, the app creates the admin user if it does not already exist. Admin login: `/admin/login`; admin panel: `/admin`.

## Product dataset CSV
Admin dashboard → Product management → Import product dataset.

Required column: `name`. Optional columns:

- `category`
- `price`
- `description`
- `image_url` (publicly accessible image URL)
- `product_url` (product detail or retailer URL)
- `featured` (`yes`, `true`, `1` to show a featured tag and prioritize it)

Download `static/product_dataset_template.csv` for a sample. The app imports catalogue records; it does not train an AI model from this CSV.

## Render deployment
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:app --bind 0.0.0.0:$PORT`
- Set environment variables: `SECRET_KEY` (long random value), `ADMIN_USERNAME`, `ADMIN_PASSWORD`, and optionally `DATABASE_URL`.
- Set `FLASK_DEBUG=0` or leave it unset.

**Persistence note:** Render's free web service filesystem is ephemeral. For production, use a persistent database (such as Render PostgreSQL) and persistent object storage for user-uploaded images. The local SQLite database and uploaded files can be lost on redeploy/restart on an ephemeral instance. Existing deployments with SQLite should back up their data before changing database configuration.

## Existing database compatibility
The `Product` model creates a new `product` table and does not rename or delete the existing user, opinion, suggestion, contact or dataset tables. SQLAlchemy `create_all()` creates missing tables but does not perform schema migrations for changed columns.
