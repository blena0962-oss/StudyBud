
from flask import Flask, render_template, request, session, redirect, url_for
import sqlite3
import os
from dotenv import load_dotenv
from groq import Groq

from werkzeug.security import generate_password_hash, check_password_hash
from curriculum import get_subjects
from topics import grade_7, grade_8, grade_9, grade_10, grade_11, grade_12


# ==============================
# AI CONFIGURATION
# ==============================

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
client = Groq(api_key=api_key) if api_key else None


# ==============================
# GENERATE AI LESSON
# ==============================

def generate_lesson(subject, unit, grade, style):

    if not client:
        return "AI is not configured. Please check the API key."

    prompt = f"""
You are StudyBud, a friendly AI study tutor.

Student grade: {grade}
Subject: {subject}
Unit: {unit}
Teaching style: {style}

Follow these teaching-style instructions:

- Bestie: Explain casually and warmly, like a supportive best friend.
  Use relatable examples, storytelling and fun expressions.

- Teacher: Explain clearly and systematically, like a classroom teacher.
  Use headings, definitions and examples.

- Deep Dive: Explain thoroughly, explore important details,
  give multiple examples and explain difficult concepts step by step.

Explain this topic in a way a Grade {grade} Ethiopian student
can understand.

Include:
1. A simple introduction.
2. Clear explanations of the main ideas.
3. Examples where useful.
4. A short summary.
5. Three revision questions.

Be accurate, encouraging, and age-appropriate.
"""

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )

        return response.choices[0].message.content

    except Exception as e:
        print("AI lesson error:", e)
        return "Sorry! StudyBud couldn't generate this lesson. Please try again."


# ==============================
# ASK STUDYBUD
# ==============================

def answer_question(subject, unit, grade, question,
                    history=None, lesson_content="", style="Teacher"):

    if not client:
        return "AI is not configured. Please check the API key."

    messages = [
        {
            "role": "system",
            "content": f"""
You are StudyBud, a friendly and patient AI tutor.

The student is in Grade {grade}.
Subject: {subject}
Current unit: {unit}
Teaching style: {style}

Here is the lesson the student is studying:

{lesson_content[:6000]}

Answer questions clearly and accurately at the student's grade level.
Use simple explanations and examples.
Use the lesson above as context whenever relevant.
Stay focused on helping the student understand.
"""
        }
    ]

    if history:
        for message in history[-6:]:
            if (
                isinstance(message, dict)
                and message.get("role") in ["user", "assistant"]
                and isinstance(message.get("content"), str)
            ):
                messages.append({
                    "role": message["role"],
                    "content": message["content"][:500]
                })

    messages.append({
        "role": "user",
        "content": question
    })

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=messages,
            temperature=0.7
        )

        return response.choices[0].message.content

    except Exception as e:
        print("AI question error:", e)
        return "Sorry! I couldn't answer that right now. Please try again."


# ==============================
# FLASK CONFIGURATION
# ==============================

app = Flask(__name__)
app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "studybud-development-key-change-later"
)

if client:
    print("StudyBud AI is configured!")
else:
    print("StudyBud AI key was not found.")


# ==============================
# CURRICULUM TOPICS
# ==============================

TOPICS = {
    7: grade_7,
    8: grade_8,
    9: grade_9,
    10: grade_10,
    11: grade_11,
    12: grade_12
}


def get_topics(grade, stream, subject):

    grade_topics = TOPICS.get(grade, {})

    if grade in [11, 12]:
        grade_topics = grade_topics.get(stream, {})

    return grade_topics.get(subject, [])


# ==============================
# HOME PAGE
# ==============================

@app.route("/")
def home():
    return render_template("index.html")


# ==============================
# REGISTER
# ==============================

@app.route("/register", methods=["POST"])
def register():

    try:
        full_name = request.form["full_name"].strip()
        username = request.form["username"].strip()
        age = int(request.form["age"])
        grade = int(request.form["grade"])
        stream = request.form.get("stream") or None
        password = request.form["password"]

    except (KeyError, ValueError):
        return "Please enter valid registration details.", 400

    if not full_name or not username or not password:
        return "Please complete all required fields.", 400

    if grade not in range(7, 13):
        return "Please select a valid grade.", 400

    if age < 12 or age > 45:
        return "Please enter a valid age.", 400

    if grade in [11, 12]:
        if stream not in ["Natural Science", "Social Science"]:
            return "Please select a valid stream.", 400
    else:
        stream = None

    hashed_password = generate_password_hash(password)

    connection = sqlite3.connect("studybud.db")
    cursor = connection.cursor()

    try:
        cursor.execute("""
            INSERT INTO students
            (full_name, username, age, grade, stream, password)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (full_name, username, age, grade, stream, hashed_password))

        connection.commit()

        session.clear()
        session["student_id"] = cursor.lastrowid

        return redirect(url_for("dashboard"))

    except sqlite3.IntegrityError:
        return "That username is already taken. Please choose another."

    finally:
        connection.close()


# ==============================
# LOGIN
# ==============================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        connection = sqlite3.connect("studybud.db")
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id, password FROM students WHERE username = ?",
            (username,)
        )

        student = cursor.fetchone()
        connection.close()

        if student and check_password_hash(student[1], password):
            session.clear()
            session["student_id"] = student[0]

            return redirect(url_for("dashboard"))

        return "Invalid username or password."

    return render_template("login.html")


# ==============================
# STUDENT DASHBOARD
# ==============================

@app.route("/dashboard")
def dashboard():

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect("studybud.db")
    cursor = connection.cursor()

    cursor.execute(
        "SELECT full_name, grade, stream FROM students WHERE id = ?",
        (session["student_id"],)
    )

    student = cursor.fetchone()
    connection.close()

    if student is None:
        session.clear()
        return redirect(url_for("login"))

    full_name = student[0]
    grade = int(student[1])
    stream = student[2]

    subjects = get_subjects(grade, stream)

    return render_template(
        "dashboard.html",
        full_name=full_name,
        grade=grade,
        stream=stream,
        subjects=subjects
    )


# ==============================
# SUBJECT TOPICS PAGE
# ==============================

@app.route("/subject/<subject>")
def subject_topics(subject):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect("studybud.db")
    cursor = connection.cursor()

    cursor.execute(
        "SELECT grade, stream FROM students WHERE id = ?",
        (session["student_id"],)
    )

    student = cursor.fetchone()
    connection.close()

    if student is None:
        session.clear()
        return redirect(url_for("login"))

    grade = int(student[0])
    stream = student[1]

    units = get_topics(grade, stream, subject)

    if not units:
        return "No topics found for this subject.", 404

    return render_template(
        "topics.html",
        subject=subject,
        units=units,
        grade=grade
    )


# ==============================
# INDIVIDUAL AI LESSON PAGE
# ==============================

@app.route("/lesson/<subject>/<int:unit_index>")
def lesson(subject, unit_index):

    if "student_id" not in session:
        return redirect(url_for("login"))

    connection = sqlite3.connect("studybud.db")
    cursor = connection.cursor()

    cursor.execute(
        "SELECT grade, stream FROM students WHERE id = ?",
        (session["student_id"],)
    )

    student = cursor.fetchone()
    connection.close()

    if student is None:
        session.clear()
        return redirect(url_for("login"))

    grade = int(student[0])
    stream = student[1]

    units = get_topics(grade, stream, subject)

    if not units or unit_index < 0 or unit_index >= len(units):
        return "Lesson not found.", 404

    unit = units[unit_index]

    style = request.args.get("style", "Bestie")

    if style not in ["Bestie", "Teacher", "Deep Dive"]:
        style = "Bestie"

    lesson_content = generate_lesson(
        subject,
        unit,
        grade,
        style
    )

    # Give every lesson its own chat history
    chat_key = f"chat_{grade}_{subject}_{unit_index}"
    chat_history = session.get(chat_key, [])

    return render_template(
        "lesson.html",
        subject=subject,
        unit=unit,
        grade=grade,
        lesson_content=lesson_content,
        unit_index=unit_index,
        style=style,
        chat_history=chat_history
    )


# ==============================
# ASK STUDYBUD ROUTE
# ==============================

@app.route("/ask", methods=["POST"])
def ask():

    if "student_id" not in session:
        return redirect(url_for("login"))

    subject = request.form.get("subject", "")
    unit_index = request.form.get("unit_index", type=int)
    question = request.form.get("question", "").strip()
    lesson_content = request.form.get("lesson_content", "")
    style = request.form.get("style", "Bestie")

    if not question or len(question) > 1000:
        return "Please enter a question under 1000 characters.", 400

    if style not in ["Bestie", "Teacher", "Deep Dive"]:
        style = "Bestie"

    connection = sqlite3.connect("studybud.db")
    cursor = connection.cursor()

    cursor.execute(
        "SELECT grade, stream FROM students WHERE id = ?",
        (session["student_id"],)
    )

    student = cursor.fetchone()
    connection.close()

    if student is None:
        session.clear()
        return redirect(url_for("login"))

    grade = int(student[0])
    stream = student[1]

    units = get_topics(grade, stream, subject)

    if not units or unit_index is None or not (0 <= unit_index < len(units)):
        return "Lesson not found.", 404

    unit = units[unit_index]

    # Keep chat history separate for each lesson
    chat_key = f"chat_{grade}_{subject}_{unit_index}"
    history = session.get(chat_key, [])

    answer = answer_question(
        subject,
        unit,
        grade,
        question,
        history,
        lesson_content,
        style
    )

    history.extend([
        {"role": "user", "content": question},
        {"role": "assistant", "content": answer}
    ])

    # Keep a short history to avoid making the session cookie too large
    display_history = history[-8:]

    session[chat_key] = [
        {
            "role": message["role"],
            "content": message["content"][:500]
        }
        for message in history[-6:]
    ]

    return render_template(
        "lesson.html",
        subject=subject,
        unit=unit,
        grade=grade,
        lesson_content=lesson_content,
        chat_history=display_history,
        unit_index=unit_index,
        style=style
    )


# ==============================
# LOGOUT
# ==============================

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


# ==============================
# RUN STUDYBUD
# ==============================

if __name__ == "__main__":
    app.run(debug=True)
