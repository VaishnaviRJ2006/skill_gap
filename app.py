import os
import re
import sqlite3
import joblib

from functools import wraps
from flask import ( 
    Flask, render_template, request,
    redirect, url_for, session, flash, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
MODEL_PATH = os.path.join(BASE_DIR, "model", "skillgap_model.pkl")
DB_PATH = os.path.join(INSTANCE_DIR, "skillgap.db")

os.makedirs(INSTANCE_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "change-this-secret-key-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 100 * 1024


# -------------------------------------------------
# JOB ROLES AND REQUIRED SKILLS
# -------------------------------------------------

ROLES = {
    "Data Analyst": [
        "python", "sql", "excel", "power bi",
        "statistics", "pandas", "data visualization"
    ],
    "Data Scientist": [
        "python", "sql", "statistics", "machine learning",
        "pandas", "numpy", "data visualization"
    ],
    "Machine Learning Engineer": [
        "python", "machine learning", "deep learning",
        "numpy", "pandas", "scikit-learn", "statistics"
    ],
    "AI Engineer": [
        "python", "machine learning", "deep learning",
        "nlp", "tensorflow", "pytorch", "statistics"
    ],
    "Python Developer": [
        "python", "oop", "flask", "django",
        "sql", "rest api", "git"
    ],
    "Web Developer": [
        "html", "css", "javascript", "python",
        "sql", "rest api", "git"
    ],
    "Java Developer": [
        "java", "oop", "spring boot", "sql",
        "rest api", "git", "data structures"
    ],
    "Cloud Engineer": [
        "cloud computing", "aws", "docker",
        "linux", "git", "networking", "python"
    ],
    "Cyber Security Analyst": [
        "networking", "linux", "python",
        "cyber security", "sql", "ethical hacking"
    ],
    "Database Administrator": [
        "sql", "mysql", "database management",
        "database design", "backup", "linux", "python"
    ]
}


# -------------------------------------------------
# PROJECT DETAILS
# -------------------------------------------------

PROJECTS = {
    "data-dashboard": {
        "title": "Interactive Data Analytics Dashboard",
        "category": "Data Analytics",
        "description": (
            "Build an interactive dashboard that analyses "
            "student or business data and displays useful insights."
        ),
        "skills": ["Python", "Pandas", "SQL", "Power BI"],
        "features": [
            "Upload and clean datasets",
            "Display charts and graphs",
            "Filter data by category",
            "Show important performance metrics"
        ],
        "steps": [
            "Collect a sample dataset.",
            "Clean the data using Pandas.",
            "Store the data in MySQL.",
            "Create charts and visualizations.",
            "Build the dashboard interface."
        ]
    },
    "student-performance": {
        "title": "Student Performance Prediction",
        "category": "Machine Learning",
        "description": (
            "Create a machine learning application that "
            "analyses student performance and identifies "
            "students who may need additional academic support."
        ),
        "skills": ["Python", "Pandas", "Statistics", "Machine Learning"],
        "features": [
            "Student data input",
            "Performance analysis",
            "Prediction results",
            "Visual performance reports"
        ],
        "steps": [
            "Collect student performance data.",
            "Clean and preprocess the dataset.",
            "Explore the data using Pandas.",
            "Train a machine learning model.",
            "Build a web application to display predictions."
        ]
    },
    "career-recommender": {
        "title": "AI Career Recommendation System",
        "category": "Artificial Intelligence",
        "description": (
            "Recommend suitable IT career paths based on "
            "a student's interests and current technical skills."
        ),
        "skills": ["Python", "Machine Learning", "NLP", "SQL"],
        "features": [
            "Student skill input",
            "Career suggestions",
            "Skill comparison",
            "Career preparation recommendations"
        ],
        "steps": [
            "Collect sample career and skill data.",
            "Prepare the dataset.",
            "Build a text classification model.",
            "Create a recommendation engine.",
            "Connect the model to a web interface."
        ]
    },
    "secure-chat": {
        "title": "Secure Chat Application",
        "category": "Cyber Security",
        "description": (
            "Develop a basic chat application with secure "
            "authentication and protected message handling."
        ),
        "skills": ["Python", "Flask", "SQL", "Cyber Security"],
        "features": [
            "User registration",
            "Login authentication",
            "Chat interface",
            "Protected message storage"
        ],
        "steps": [
            "Create the login and registration system.",
            "Design the chat interface.",
            "Create the message database.",
            "Add secure authentication.",
            "Test message handling."
        ]
    },
    "inventory-system": {
        "title": "Online Inventory Management System",
        "category": "Software Development",
        "description": (
            "Develop an application to manage products, "
            "stock levels and inventory records."
        ),
        "skills": ["Python", "SQL", "HTML", "CSS"],
        "features": [
            "Add and update products",
            "Track stock levels",
            "Search products",
            "Generate inventory reports"
        ],
        "steps": [
            "Design the product database.",
            "Create product management pages.",
            "Connect the backend to the database.",
            "Add inventory tracking.",
            "Test all operations."
        ]
    },
    "weather-app": {
        "title": "Weather Information Application",
        "category": "Python Development",
        "description": (
            "Build an application that displays weather "
            "information using a weather API."
        ),
        "skills": ["Python", "Flask", "REST API", "HTML", "CSS"],
        "features": [
            "Search for a city",
            "Display temperature",
            "Show weather conditions",
            "Display humidity and wind information"
        ],
        "steps": [
            "Create a weather service account.",
            "Learn how to make API requests.",
            "Build a Flask backend.",
            "Create the weather interface.",
            "Display API results."
        ]
    }
}


# -------------------------------------------------
# DATABASE
# -------------------------------------------------

def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS analyses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                target_role TEXT NOT NULL,
                sentence TEXT NOT NULL,
                match_percentage INTEGER NOT NULL,
                existing_skills TEXT NOT NULL,
                missing_skills TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                task TEXT NOT NULL,
                week INTEGER NOT NULL,
                completed INTEGER DEFAULT 0,
                UNIQUE(user_id, task, week),
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)


init_db()


# -------------------------------------------------
# LOGIN PROTECTION
# -------------------------------------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please login to continue.", "warning")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# -------------------------------------------------
# SKILL EXTRACTION
# -------------------------------------------------

ALL_SKILLS = sorted(
    {skill for skills in ROLES.values() for skill in skills},
    key=len,
    reverse=True
)


def extract_skills(sentence):
    text = sentence.lower()
    found = []

    for skill in ALL_SKILLS:
        pattern = r"(?<!\w)" + re.escape(skill) + r"(?!\w)"
        if re.search(pattern, text):
            found.append(skill)

    return list(dict.fromkeys(found))


# -------------------------------------------------
# ROADMAP GENERATION
# -------------------------------------------------

def create_roadmap(missing_skills):
    roadmap = []

    for index, skill in enumerate(missing_skills):
        week = (index // 2) + 1

        roadmap.append({
            "week": week,
            "task": f"Learn {skill.title()}",
            "description": (
                f"Study the fundamentals of {skill.title()} "
                "and complete practical exercises."
            )
        })

    return roadmap


# -------------------------------------------------
# ANALYSIS ENGINE
# -------------------------------------------------

def analyze_skills(sentence, role):
    if role not in ROLES:
        raise ValueError("Invalid job role.")

    existing = extract_skills(sentence)
    required = ROLES[role]

    matched = [skill for skill in required if skill in existing]
    missing = [skill for skill in required if skill not in existing]

    percentage = round((len(matched) / len(required)) * 100)

    prediction = "moderate"
    confidence = 0

    if os.path.exists(MODEL_PATH):
        model = joblib.load(MODEL_PATH)
        prediction = model.predict([sentence])[0]

        if hasattr(model, "predict_proba"):
            confidence = round(
                float(max(model.predict_proba([sentence])[0])) * 100
            )

    return {
        "existing": matched,
        "missing": missing,
        "percentage": percentage,
        "prediction": prediction,
        "confidence": confidence,
        "roadmap": create_roadmap(missing)
    }


# -------------------------------------------------
# HOME
# -------------------------------------------------

@app.route("/")
def home():
    return render_template("index.html")


# -------------------------------------------------
# REGISTER
# -------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not name or not email or not password:
            flash("Please complete all fields.", "danger")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.", "danger")
            return redirect(url_for("register"))

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return redirect(url_for("register"))

        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO users (name, email, password) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password))
                )

            flash("Registration successful. Please login.", "success")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Email is already registered.", "danger")

    return render_template("register.html")


# -------------------------------------------------
# LOGIN
# -------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE email = ?", (email,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]

            flash("Welcome back!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


# -------------------------------------------------
# LOGOUT
# -------------------------------------------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have logged out.", "info")
    return redirect(url_for("home"))


# -------------------------------------------------
# DASHBOARD
# -------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    with get_db() as db:
        analyses = db.execute(
            """SELECT * FROM analyses
               WHERE user_id = ?
               ORDER BY id DESC""",
            (session["user_id"],)
        ).fetchall()

        total_completed = db.execute(
            """SELECT COUNT(*) AS total FROM progress
               WHERE user_id = ? AND completed = 1""",
            (session["user_id"],)
        ).fetchone()["total"]

        total_tasks = db.execute(
            "SELECT COUNT(*) AS total FROM progress WHERE user_id = ?",
            (session["user_id"],)
        ).fetchone()["total"]

    latest = analyses[0] if analyses else None

    return render_template(
        "dashboard.html",
        analyses=analyses,
        latest=latest,
        completed=total_completed,
        total_tasks=total_tasks
    )


# -------------------------------------------------
# ANALYZE SKILLS
# -------------------------------------------------

@app.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    result = None

    if request.method == "POST":
        sentence = request.form.get("sentence", "").strip()
        role = request.form.get("role", "")

        if len(sentence) < 5:
            flash("Please enter a longer description of your skills.", "warning")
        elif len(sentence) > 2000:
            flash("Please keep your description under 2000 characters.", "warning")
        elif role not in ROLES:
            flash("Please select a valid job role.", "danger")
        else:
            result = analyze_skills(sentence, role)

            with get_db() as db:
                cursor = db.execute(
                    """INSERT INTO analyses
                    (user_id, target_role, sentence, match_percentage,
                     existing_skills, missing_skills)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        session["user_id"],
                        role,
                        sentence,
                        result["percentage"],
                        ",".join(result["existing"]),
                        ",".join(result["missing"])
                    )
                )

                analysis_id = cursor.lastrowid

                for item in result["roadmap"]:
                    db.execute(
                        """INSERT OR IGNORE INTO progress
                        (user_id, task, week)
                        VALUES (?, ?, ?)""",
                        (
                            session["user_id"],
                            item["task"],
                            item["week"]
                        )
                    )

            result["role"] = role
            result["sentence"] = sentence

    return render_template(
        "analyze.html",
        roles=list(ROLES.keys()),
        result=result
    )


# -------------------------------------------------
# PROJECT RECOMMENDATIONS
# -------------------------------------------------

@app.route("/projects")
@login_required
def projects():
    return render_template(
        "projects.html",
        projects=PROJECTS
    )


@app.route("/projects/<project_id>")
@login_required
def project_detail(project_id):
    project = PROJECTS.get(project_id)

    if not project:
        flash("Project not found.", "warning")
        return redirect(url_for("projects"))

    return render_template(
        "project_detail.html",
        project=project
    )


# -------------------------------------------------
# PROGRESS TRACKER
# -------------------------------------------------

@app.route("/progress")
@login_required
def progress():
    with get_db() as db:
        tasks = db.execute(
            """SELECT * FROM progress
               WHERE user_id = ?
               ORDER BY week ASC, id ASC""",
            (session["user_id"],)
        ).fetchall()

    grouped = {}

    for task in tasks:
        grouped.setdefault(task["week"], []).append(task)

    return render_template(
        "progress.html",
        grouped=grouped,
        tasks=tasks
    )


@app.route("/progress/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle_progress(task_id):
    with get_db() as db:
        task = db.execute(
            """SELECT * FROM progress
               WHERE id = ? AND user_id = ?""",
            (task_id, session["user_id"])
        ).fetchone()

        if task:
            new_value = 0 if task["completed"] else 1

            db.execute(
                "UPDATE progress SET completed = ? WHERE id = ?",
                (new_value, task_id)
            )

    return redirect(url_for("progress"))


# -------------------------------------------------
# JSON API
# -------------------------------------------------

@app.route("/api/analyze", methods=["POST"])
@login_required
def api_analyze():
    data = request.get_json(silent=True) or {}

    sentence = str(data.get("sentence", "")).strip()
    role = data.get("role", "")

    if not sentence or role not in ROLES:
        return jsonify({"error": "Valid sentence and role required."}), 400

    result = analyze_skills(sentence, role)

    return jsonify({
        "target_role": role,
        "match_percentage": result["percentage"],
        "existing_skills": result["existing"],
        "missing_skills": result["missing"],
        "model_prediction": result["prediction"],
        "model_confidence": result["confidence"],
        "roadmap": result["roadmap"]
    })


if __name__ == "__main__":
    app.run(debug=True)
