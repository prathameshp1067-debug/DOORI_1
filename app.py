import os, csv, io, uuid, secrets
from datetime import datetime
from functools import wraps
from urllib.parse import urlparse

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory, abort
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-secret")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///doori.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "uploads")
ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp"}
ALLOWED_DATA = {"csv"}
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="user", nullable=False)

class Opinion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    image_name = db.Column(db.String(255), nullable=False)
    opinion = db.Column(db.String(40), nullable=False)
    comment = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Suggestion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ContactMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(160), nullable=False)
    subject = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    category = db.Column(db.String(80), nullable=False, default="Other")
    price = db.Column(db.String(40), default="")
    description = db.Column(db.Text, default="")
    image_url = db.Column(db.String(600), default="")
    product_url = db.Column(db.String(600), default="")
    featured = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class DatasetEntry(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    source = db.Column(db.String(255), default="manual")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

def csrf_token():
    if "_csrf" not in session:
        session["_csrf"] = secrets.token_urlsafe(24)
    return session["_csrf"]

app.jinja_env.globals["csrf_token"] = csrf_token

@app.before_request
def protect_forms():
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        if not sent or not secrets.compare_digest(sent, session.get("_csrf", "")):
            abort(400, "Invalid form token. Refresh and try again.")

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("user_login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if session.get("role") != "admin":
            flash("Admin access is required.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper

def allowed_file(filename, extensions):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in extensions

def safe_http_url(value):
    value = (value or "").strip()
    if not value:
        return ""
    parsed = urlparse(value)
    return value if parsed.scheme in {"http", "https"} and parsed.netloc else ""

@app.route("/")
def home():
    products = Product.query.order_by(Product.featured.desc(), Product.created_at.desc()).limit(8).all()
    return render_template("index.html", products=products)

@app.route("/explore")
def explore():
    term = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    query = Product.query
    if term:
        query = query.filter((Product.name.ilike(f"%{term}%")) | (Product.description.ilike(f"%{term}%")))
    if category:
        query = query.filter(Product.category.ilike(category))
    products = query.order_by(Product.featured.desc(), Product.created_at.desc()).all()
    categories = [row[0] for row in db.session.query(Product.category).distinct().order_by(Product.category).all()]
    return render_template("explore.html", products=products, categories=categories, term=term, selected_category=category)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 2 or "@" not in email or len(password) < 8:
            flash("Enter a valid name/email and a password of at least 8 characters.", "error")
        elif User.query.filter((User.username == username) | (User.email == email)).first():
            flash("That username or email is already registered.", "error")
        else:
            user = User(username=username, email=email, password_hash=generate_password_hash(password))
            db.session.add(user); db.session.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("user_login"))
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def user_login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip()
        user = User.query.filter((User.username == identity) | (User.email == identity.lower())).first()
        if user and user.role == "user" and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["user_id"], session["username"], session["role"] = user.id, user.username, "user"
            return redirect(url_for("dashboard"))
        flash("Incorrect user login details.", "error")
    return render_template("auth.html", mode="login")

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = os.environ.get("ADMIN_USERNAME", "admin")
        password = os.environ.get("ADMIN_PASSWORD")
        user = User.query.filter_by(username=username, role="admin").first()
        if user and password and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["user_id"], session["username"], session["role"] = user.id, user.username, "admin"
            return redirect(url_for("admin_dashboard"))
        flash("Admin login failed. Configure ADMIN_PASSWORD and restart.", "error")
    return render_template("auth.html", mode="admin")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    opinions = Opinion.query.filter_by(user_id=session["user_id"]).order_by(Opinion.created_at.desc()).all()
    return render_template("dashboard.html", opinions=opinions)

@app.route("/submit-opinion", methods=["POST"])
@login_required
def submit_opinion():
    image = request.files.get("photo")
    opinion = request.form.get("opinion", "")
    comment = request.form.get("comment", "").strip()
    if not image or not image.filename or not allowed_file(image.filename, ALLOWED_IMAGES):
        flash("Choose a JPG, JPEG, PNG, or WEBP image.", "error")
        return redirect(url_for("dashboard"))
    if opinion not in {"Worth buying", "Not worth buying", "Good value", "Need more advice"}:
        flash("Choose one of the available opinions.", "error")
        return redirect(url_for("dashboard"))
    safe_name = secure_filename(image.filename)
    stored = f"{uuid.uuid4().hex}_{safe_name}"
    image.save(os.path.join(app.config["UPLOAD_FOLDER"], stored))
    db.session.add(Opinion(user_id=session["user_id"], image_name=stored, opinion=opinion, comment=comment))
    db.session.commit()
    flash("Your photo and opinion have been submitted.", "success")
    return redirect(url_for("dashboard"))

@app.route("/uploads/<path:filename>")
@login_required
def uploaded_file(filename):
    # Users may view only their own uploaded images; admins may view all.
    if session.get("role") != "admin":
        own = Opinion.query.filter_by(user_id=session["user_id"], image_name=filename).first()
        if not own: abort(404)
    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

@app.route("/suggestion", methods=["GET", "POST"])
def suggestion():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        message = request.form.get("message", "").strip()
        if len(name) < 2 or len(message) < 5:
            flash("Please enter your name and a suggestion of at least 5 characters.", "error")
        else:
            db.session.add(Suggestion(user_id=session.get("user_id"), name=name, message=message))
            db.session.commit()
            flash("Thank you. Your suggestion has been received.", "success")
            return redirect(url_for("suggestion"))
    return render_template("suggestion.html")

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        values = [request.form.get(k, "").strip() for k in ("name", "email", "subject", "message")]
        if any(not v for v in values) or "@" not in values[1]:
            flash("Please complete all fields with a valid email.", "error")
        else:
            db.session.add(ContactMessage(name=values[0], email=values[1], subject=values[2], message=values[3]))
            db.session.commit()
            flash("Your message has been sent.", "success")
            return redirect(url_for("contact"))
    return render_template("contact.html")

@app.route("/admin")
@admin_required
def admin_dashboard():
    return render_template("admin.html",
        opinions=Opinion.query.order_by(Opinion.created_at.desc()).all(),
        suggestions=Suggestion.query.order_by(Suggestion.created_at.desc()).all(),
        messages=ContactMessage.query.order_by(ContactMessage.created_at.desc()).all(),
        entries=DatasetEntry.query.order_by(DatasetEntry.created_at.desc()).all(),
        products=Product.query.order_by(Product.created_at.desc()).all())


@app.route("/admin/products/add", methods=["POST"])
@admin_required
def product_add():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Product name is required.", "error")
    else:
        db.session.add(Product(name=name, category=request.form.get("category", "Other").strip() or "Other",
            price=request.form.get("price", "").strip(), description=request.form.get("description", "").strip(),
            image_url=safe_http_url(request.form.get("image_url")), product_url=safe_http_url(request.form.get("product_url")),
            featured=request.form.get("featured") == "on"))
        db.session.commit()
        flash("Product added to the DOORI catalogue.", "success")
    return redirect(url_for("admin_dashboard") + "#products")

@app.route("/admin/products/upload", methods=["POST"])
@admin_required
def product_upload():
    file = request.files.get("products")
    if not file or not file.filename or not allowed_file(file.filename, ALLOWED_DATA):
        flash("Upload a CSV file.", "error")
        return redirect(url_for("admin_dashboard") + "#products")
    try:
        reader = csv.DictReader(io.StringIO(file.stream.read().decode("utf-8-sig")))
        if not reader.fieldnames or "name" not in reader.fieldnames:
            raise ValueError("CSV must include a name column. Other supported columns: category, price, description, image_url, product_url, featured.")
        count = 0
        for row in reader:
            name = (row.get("name") or "").strip()
            if not name:
                continue
            db.session.add(Product(name=name, category=(row.get("category") or "Other").strip() or "Other",
                price=(row.get("price") or "").strip(), description=(row.get("description") or "").strip(),
                image_url=safe_http_url(row.get("image_url")), product_url=safe_http_url(row.get("product_url")),
                featured=(row.get("featured") or "").strip().lower() in {"1", "true", "yes", "y"}))
            count += 1
        db.session.commit()
        flash(f"Imported {count} products.", "success")
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        db.session.rollback()
        flash(f"Product import failed: {exc}", "error")
    return redirect(url_for("admin_dashboard") + "#products")

@app.route("/admin/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    db.session.delete(product)
    db.session.commit()
    flash("Product removed from catalogue.", "success")
    return redirect(url_for("admin_dashboard") + "#products")

@app.route("/admin/dataset/add", methods=["POST"])
@admin_required
def dataset_add():
    label = request.form.get("label", "").strip()
    description = request.form.get("description", "").strip()
    if label:
        db.session.add(DatasetEntry(label=label, description=description))
        db.session.commit()
        flash("Dataset entry added.", "success")
    else:
        flash("Dataset label is required.", "error")
    return redirect(url_for("admin_dashboard") + "#dataset")

@app.route("/admin/dataset/upload", methods=["POST"])
@admin_required
def dataset_upload():
    file = request.files.get("dataset")
    if not file or not file.filename or not allowed_file(file.filename, ALLOWED_DATA):
        flash("Upload a CSV file.", "error")
        return redirect(url_for("admin_dashboard") + "#dataset")
    try:
        stream = io.StringIO(file.stream.read().decode("utf-8-sig"))
        reader = csv.DictReader(stream)
        if not reader.fieldnames or "label" not in reader.fieldnames:
            raise ValueError("CSV must include a 'label' column. Optional column: description.")
        count = 0
        for row in reader:
            label = (row.get("label") or "").strip()
            if label:
                db.session.add(DatasetEntry(label=label, description=(row.get("description") or "").strip(), source=secure_filename(file.filename)))
                count += 1
        db.session.commit()
        flash(f"Imported {count} dataset rows.", "success")
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        db.session.rollback()
        flash(f"CSV import failed: {exc}", "error")
    return redirect(url_for("admin_dashboard") + "#dataset")

@app.route("/admin/dataset/<int:entry_id>/delete", methods=["POST"])
@admin_required
def dataset_delete(entry_id):
    entry = DatasetEntry.query.get_or_404(entry_id)
    db.session.delete(entry); db.session.commit()
    flash("Dataset entry deleted.", "success")
    return redirect(url_for("admin_dashboard") + "#dataset")

@app.errorhandler(413)
def too_large(_):
    return "Upload too large. Maximum file size is 8 MB.", 413

def initialize():
    with app.app_context():
        db.create_all()
        admin_name = os.environ.get("ADMIN_USERNAME", "admin")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if admin_password and not User.query.filter_by(username=admin_name, role="admin").first():
            db.session.add(User(username=admin_name, email="admin@doori.local",
                password_hash=generate_password_hash(admin_password), role="admin"))
            db.session.commit()

initialize()

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
