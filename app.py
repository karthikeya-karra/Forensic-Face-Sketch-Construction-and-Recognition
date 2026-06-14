import os
import base64
from functools import wraps

from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from werkzeug.utils import secure_filename

from models import db, User, Person, bcrypt

from utils import (
    get_face_encoding,
    serialize_encoding,
    find_matches,
    convert_to_sketch_in_memory,
    enhance_sketch_for_recognition
)

from utils_fast_search import search_face
from feature_mapper import map_description_to_features
import cv2

app = Flask(__name__)

# -----------------------------
# CONFIG
# -----------------------------
app.config['SECRET_KEY'] = 'your_super_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///thirdeye_db.sqlite3'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'static/person_db'
app.config['SKETCH_UPLOAD_FOLDER'] = 'static/uploads'
app.config['DATASET_FOLDER'] = 'criminal_dataset'

db.init_app(app)
bcrypt.init_app(app)


# -----------------------------
# AUTH DECORATORS
# -----------------------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please login first", "danger")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session or session.get("role") != "admin":
            flash("Admin access required", "danger")
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return decorated


# -----------------------------
# DATASET IMPORT
# -----------------------------
def import_dataset():
    dataset_dir = app.config['DATASET_FOLDER']

    if not os.path.exists(dataset_dir):
        print("Dataset folder not found")
        return

    for person_name in os.listdir(dataset_dir):
        person_folder = os.path.join(dataset_dir, person_name)

        if not os.path.isdir(person_folder):
            continue

        readable_name = person_name.replace("_", " ")
        print("Processing:", readable_name)

        details_path = os.path.join(person_folder, "details.txt")
        description = "Imported dataset criminal"

        if os.path.exists(details_path):
            try:
                with open(details_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                    if content:
                        description = content
            except:
                pass

        for image_file in os.listdir(person_folder):
            if not image_file.lower().endswith(('.jpg', '.jpeg', '.png')):
                continue

            image_path = os.path.join(person_folder, image_file)
            encoding = get_face_encoding(image_path)

            if encoding is None:
                print("Face not detected:", image_file)
                continue

            serialized = serialize_encoding(encoding)
            filename = person_name + "_" + image_file
            save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)

            try:
                with open(image_path, "rb") as src:
                    with open(save_path, "wb") as dst:
                        dst.write(src.read())
            except:
                continue

            existing = Person.query.filter_by(name=readable_name).first()
            if existing:
                existing.person_details = description
                existing.face_encoding = serialized
                existing.image_path = filename
            else:
                person = Person(
                    name=readable_name,
                    person_details=description,
                    image_path=filename,
                    face_encoding=serialized
                )
                db.session.add(person)

    db.session.commit()
    print("Dataset import complete")


# -----------------------------
# HOME
# -----------------------------
@app.route('/')
def home():
    return render_template("home.html")


# -----------------------------
# REGISTER
# -----------------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        if User.query.filter_by(username=username).first():
            flash("Username already exists", "danger")
            return redirect(url_for('register'))

        new_user = User(username=username, password=password, role="user")
        db.session.add(new_user)
        db.session.commit()

        flash("Account created", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


# -----------------------------
# LOGIN
# -----------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role

            if user.role == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("sketch_constructor"))

        flash("Invalid credentials", "danger")

    return render_template("login.html")


# -----------------------------
# LOGOUT
# -----------------------------
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out", "info")
    return redirect(url_for("home"))


# -----------------------------
# ADMIN DASHBOARD
# -----------------------------
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    persons = Person.query.all()
    return render_template("admin_dashboard.html", persons=persons)


# -----------------------------
# IMPORT DATASET
# -----------------------------
@app.route('/admin/import_dataset')
@admin_required
def import_dataset_route():
    import_dataset()
    flash("Dataset imported successfully", "success")
    return redirect(url_for("admin_dashboard"))


# -----------------------------
# ADD PERSON
# -----------------------------
@app.route('/admin/add_person', methods=['POST'])
@admin_required
def add_person():
    name = request.form['name']
    details = request.form['person_details']
    file = request.files['photo']

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    encoding = get_face_encoding(filepath)

    if encoding is None:
        flash("No face detected", "danger")
        os.remove(filepath)
        return redirect(url_for("admin_dashboard"))

    serialized = serialize_encoding(encoding)

    person = Person(
        name=name,
        person_details=details,
        image_path=filename,
        face_encoding=serialized
    )
    db.session.add(person)
    db.session.commit()

    flash("Person added", "success")
    return redirect(url_for("admin_dashboard"))


# -----------------------------
# DELETE SINGLE PERSON
# -----------------------------
@app.route('/admin/delete_person/<int:id>')
@admin_required
def delete_person(id):
    person = Person.query.get_or_404(id)
    db.session.delete(person)
    db.session.commit()
    flash("Person removed", "success")
    return redirect(url_for("admin_dashboard"))


# -----------------------------
# DELETE MULTIPLE PERSONS
# -----------------------------
@app.route('/admin/delete_multiple', methods=['POST'])
@admin_required
def delete_multiple():
    ids = request.form.getlist("selected_ids")

    for pid in ids:
        person = Person.query.get(pid)
        if person:
            db.session.delete(person)

    db.session.commit()
    flash("Selected persons deleted", "success")
    return redirect(url_for("admin_dashboard"))


# -----------------------------
# SKETCH CONSTRUCTOR
# -----------------------------
@app.route('/sketch')
@login_required
def sketch_constructor():
    parts = {}
    base_path = "static/sketch_parts"

    if os.path.exists(base_path):
        for category in os.listdir(base_path):
            cat_path = os.path.join(base_path, category)
            if os.path.isdir(cat_path):
                parts[category] = [
                    f"{category}/{f}" for f in os.listdir(cat_path)
                ]

    return render_template("sketch.html", parts=parts)


# -----------------------------
# FACE RECOGNITION
# -----------------------------
@app.route('/recognition', methods=['GET', 'POST'])
@login_required
def recognition():
    result = None
    uploaded_image = None

    if request.method == "POST":
        file = request.files['sketch']
        filename = "temp_" + secure_filename(file.filename)
        filepath = os.path.join(app.config['SKETCH_UPLOAD_FOLDER'], filename)
        file.save(filepath)

        uploaded_image = filename

        enhanced = enhance_sketch_for_recognition(filepath)
        temp_path = filepath.replace("temp_", "enhanced_")
        cv2.imwrite(temp_path, enhanced)

        sketch_encoding = get_face_encoding(temp_path)

        if sketch_encoding is None:
            flash("Face not detected in sketch — try a clearer image", "warning")
        else:
            result = find_matches(sketch_encoding)
            if result is None:
                flash("No match found above similarity threshold", "info")

    return render_template("recognition.html", result=result, uploaded_image=uploaded_image)


# -----------------------------
# PHOTO TO SKETCH
# -----------------------------
@app.route('/photo-to-sketch', methods=['GET', 'POST'])
@login_required
def photo_to_sketch():
    sketch_data_url = None

    if request.method == 'POST':
        file = request.files['photo']
        image_bytes = file.read()
        sketch_bytes = convert_to_sketch_in_memory(image_bytes)

        if sketch_bytes:
            sketch_base64 = base64.b64encode(sketch_bytes).decode('utf-8')
            sketch_data_url = f"data:image/jpeg;base64,{sketch_base64}"

    return render_template("photo_to_sketch.html", sketch_data_url=sketch_data_url)


# -----------------------------
# CHATBOT SKETCH — fixed: unwrap nested response
# -----------------------------
@app.route('/chatbot_sketch', methods=['POST'])
def chatbot_sketch():
    data = request.get_json()
    text = data.get("description", "")
    result = map_description_to_features(text)
    return {
        "features": result["features"],
        "confidence": result["confidence"]
    }


# -----------------------------
# SERVE UPLOADS
# -----------------------------
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    if os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], filename)):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)
    if os.path.exists(os.path.join(app.config['SKETCH_UPLOAD_FOLDER'], filename)):
        return send_from_directory(app.config['SKETCH_UPLOAD_FOLDER'], filename)
    return "File not found", 404


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['SKETCH_UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['DATASET_FOLDER'], exist_ok=True)

    with app.app_context():
        db.create_all()

    app.run(debug=True)