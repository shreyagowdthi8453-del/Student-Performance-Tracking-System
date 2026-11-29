import os
import psycopg2
from psycopg2.extras import RealDictCursor
from flask import Flask, request, redirect, render_template_string
from sklearn.tree import DecisionTreeClassifier

app = Flask(__name__)


# ---------------- DATABASE ----------------

class Database:
    def __init__(self):
        self.conn = psycopg2.connect(
            os.environ["DATABASE_URL"],
            cursor_factory=RealDictCursor
        )

    def execute(self, query, params=None):
        cursor = self.conn.cursor()
        query = query.replace("?", "%s")
        cursor.execute(query, params or ())
        return cursor

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()

    def close(self):
        self.conn.close()


def get_db():
    return Database()


def create_tables():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            usn TEXT UNIQUE NOT NULL,
            email TEXT,
            department TEXT,
            semester INTEGER
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            id SERIAL PRIMARY KEY,
            usn TEXT NOT NULL,
            subject TEXT NOT NULL,
            marks INTEGER NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id SERIAL PRIMARY KEY,
            usn TEXT NOT NULL,
            subject TEXT NOT NULL,
            attendance INTEGER NOT NULL
        )
    """)

    conn.commit()
    conn.close()


create_tables()


# ---------------- COMMON DESIGN ----------------

PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Student Performance Tracking System</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <style>
        * { box-sizing: border-box; }

        body {
            font-family: Arial, sans-serif;
            background: #eef3f9;
            margin: 0;
            padding: 25px 15px;
            color: #263445;
        }

        .container {
            max-width: 1050px;
            margin: auto;
            background: white;
            padding: 30px;
            border-radius: 18px;
            box-shadow: 0 5px 25px rgba(0,0,0,0.08);
        }

        h1 {
            text-align: center;
            color: #17365d;
            margin-bottom: 25px;
        }

        h2 {
            color: #17365d;
            margin-bottom: 20px;
        }

        p { line-height: 1.6; }

        .nav {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            gap: 10px;
            margin-bottom: 25px;
        }

        .nav a {
            text-decoration: none;
            background: #17365d;
            color: white;
            padding: 11px 16px;
            border-radius: 8px;
            font-size: 14px;
        }

        .nav a:hover { background: #2867a8; }

        hr {
            border: 0;
            border-top: 1px solid #e1e7ef;
            margin-bottom: 25px;
        }

        form {
            max-width: 600px;
            margin: 20px auto;
            padding: 25px;
            background: #f8faff;
            border: 1px solid #dce6f2;
            border-radius: 14px;
            box-shadow: 0 3px 12px rgba(0,0,0,0.04);
        }

        input {
            display: block;
            width: 100%;
            padding: 13px;
            margin: 13px 0;
            border: 1px solid #cbd5e1;
            border-radius: 8px;
            background: white;
            font-size: 15px;
        }

        input:focus {
            outline: none;
            border-color: #2867a8;
            box-shadow: 0 0 0 3px #dcecff;
        }

        button {
            width: 100%;
            padding: 13px;
            margin-top: 12px;
            background: #17365d;
            color: white;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: bold;
            cursor: pointer;
        }

        button:hover { background: #2867a8; }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
            background: white;
            border-radius: 10px;
            overflow: hidden;
        }

        th, td {
            border: 1px solid #e0e7ef;
            padding: 12px;
            text-align: left;
        }

        th {
            background: #17365d;
            color: white;
        }

        tr:nth-child(even) { background: #f3f7fc; }

        .container > a {
            display: inline-block;
            padding: 11px 16px;
            margin: 8px;
            background: #e5effb;
            color: #17365d;
            text-decoration: none;
            border-radius: 8px;
        }

        .container > h3 {
            display: inline-block;
            width: 30%;
            min-width: 200px;
            padding: 25px 15px;
            margin: 10px 1%;
            background: #eaf2fc;
            color: #17365d;
            border-radius: 12px;
            text-align: center;
            border: 1px solid #d5e3f5;
        }

        @media (max-width: 600px) {
            .container { padding: 18px; }
            h1 { font-size: 23px; }

            .container > h3 {
                width: 100%;
                margin: 8px 0;
            }

            table { font-size: 12px; }
            th, td { padding: 7px; }
        }
    </style>
</head>

<body>
<div class="container">

    <h1>Student Performance Tracking System</h1>

    <div class="nav">
        <a href="/">Home</a>
        <a href="/students">Students</a>
        <a href="/marks">Add Marks</a>
        <a href="/view_marks">View Marks</a>
        <a href="/attendance">Attendance</a>
        <a href="/view_attendance">View Attendance</a>
        <a href="/performance">Performance</a>
        <a href="/ai_prediction">AI Prediction</a>
        <a href="/dashboard">Dashboard</a>
    </div>

    <hr>

    {{ content|safe }}

</div>
</body>
</html>
"""


def show_page(content):
    return render_template_string(PAGE, content=content)


# ---------------- HOME / REGISTRATION ----------------

@app.route("/")
def home():
    return show_page("""
    <h2>Student Registration</h2>
    <form action="/register" method="POST">
        <input name="name" placeholder="Student Name" required>
        <input name="usn" placeholder="USN" required>
        <input type="email" name="email" placeholder="Email" required>
        <input name="department" placeholder="Department" required>
        <input type="number" name="semester" placeholder="Semester" required>
        <button type="submit">Register</button>
    </form>
    """)


@app.route("/register", methods=["POST"])
def register():
    name = request.form["name"]
    usn = request.form["usn"]
    email = request.form["email"]
    department = request.form["department"]
    semester = request.form["semester"]

    conn = get_db()

    try:
        conn.execute("""
            INSERT INTO students
            (name, usn, email, department, semester)
            VALUES (?, ?, ?, ?, ?)
        """, (name, usn, email, department, semester))

        conn.commit()
        message = "Student registered successfully!"

    except psycopg2.IntegrityError:
        conn.rollback()
        message = "This USN is already registered."

    finally:
        conn.close()

    return show_page(f"""
        <h2>{message}</h2>
        <a href="/">Go Home</a>
        <a href="/students">View Students</a>
    """)


# ---------------- VIEW STUDENTS ----------------

@app.route("/students")
def students():
    conn = get_db()

    data = conn.execute(
        "SELECT * FROM students ORDER BY id"
    ).fetchall()

    conn.close()

    rows = ""

    for s in data:
        rows += f"""
        <tr>
            <td>{s['id']}</td>
            <td>{s['name']}</td>
            <td>{s['usn']}</td>
            <td>{s['email']}</td>
            <td>{s['department']}</td>
            <td>{s['semester']}</td>
        </tr>
        """

    return show_page(f"""
        <h2>Student Details</h2>
        <table>
        <tr>
            <th>ID</th><th>Name</th><th>USN</th>
            <th>Email</th><th>Department</th><th>Semester</th>
        </tr>
        {rows}
        </table>
    """)


# ---------------- ADD MARKS ----------------

@app.route("/marks")
def marks():
    return show_page("""
    <h2>Add Student Marks</h2>
    <form action="/add_marks" method="POST">
        <input name="usn" placeholder="Student USN" required>
        <input name="subject" placeholder="Subject" required>
        <input type="number" name="marks" min="0" max="100"
               placeholder="Marks" required>
        <button type="submit">Save Marks</button>
    </form>
    """)


@app.route("/add_marks", methods=["POST"])
def add_marks():
    usn = request.form["usn"]
    subject = request.form["subject"]
    mark = int(request.form["marks"])

    if not 0 <= mark <= 100:
        return show_page("<h2>Marks must be between 0 and 100.</h2>")

    conn = get_db()

    student = conn.execute(
        "SELECT * FROM students WHERE usn=?",
        (usn,)
    ).fetchone()

    if student is None:
        conn.close()
        return show_page(
            "<h2>Student USN not found. Register first.</h2>"
        )

    conn.execute("""
        INSERT INTO marks (usn, subject, marks)
        VALUES (?, ?, ?)
    """, (usn, subject, mark))

    conn.commit()
    conn.close()

    return show_page("""
        <h2>Marks saved successfully!</h2>
        <a href="/view_marks">View Marks</a>
    """)


# ---------------- VIEW MARKS ----------------

@app.route("/view_marks")
def view_marks():
    conn = get_db()

    data = conn.execute("""
        SELECT marks.id, students.name, marks.usn,
               marks.subject, marks.marks
        FROM marks
        JOIN students ON marks.usn = students.usn
        ORDER BY marks.id
    """).fetchall()

    conn.close()

    rows = ""

    for m in data:
        rows += f"""
        <tr>
            <td>{m['id']}</td>
            <td>{m['name']}</td>
            <td>{m['usn']}</td>
            <td>{m['subject']}</td>
            <td>{m['marks']}</td>
        </tr>
        """

    return show_page(f"""
        <h2>Student Marks</h2>
        <table>
        <tr>
            <th>ID</th><th>Name</th><th>USN</th>
            <th>Subject</th><th>Marks</th>
        </tr>
        {rows}
        </table>
    """)


# ---------------- ATTENDANCE ----------------

@app.route("/attendance")
def attendance():
    return show_page("""
    <h2>Add Attendance</h2>
    <form action="/add_attendance" method="POST">
        <input name="usn" placeholder="Student USN" required>
        <input name="subject" placeholder="Subject" required>
        <input type="number" name="attendance" min="0" max="100"
               placeholder="Attendance Percentage" required>
        <button type="submit">Save Attendance</button>
    </form>
    """)


@app.route("/add_attendance", methods=["POST"])
def add_attendance():
    usn = request.form["usn"]
    subject = request.form["subject"]
    value = int(request.form["attendance"])

    if not 0 <= value <= 100:
        return show_page(
            "<h2>Attendance must be between 0 and 100.</h2>"
        )

    conn = get_db()

    student = conn.execute(
        "SELECT * FROM students WHERE usn=?",
        (usn,)
    ).fetchone()

    if student is None:
        conn.close()
        return show_page(
            "<h2>Student USN not found. Register first.</h2>"
        )

    conn.execute("""
        INSERT INTO attendance (usn, subject, attendance)
        VALUES (?, ?, ?)
    """, (usn, subject, value))

    conn.commit()
    conn.close()

    return show_page("""
        <h2>Attendance saved successfully!</h2>
        <a href="/view_attendance">View Attendance</a>
    """)


# ---------------- VIEW ATTENDANCE ----------------

@app.route("/view_attendance")
def view_attendance():
    conn = get_db()

    data = conn.execute("""
        SELECT attendance.id, students.name, attendance.usn,
               attendance.subject, attendance.attendance
        FROM attendance
        JOIN students ON attendance.usn = students.usn
        ORDER BY attendance.id
    """).fetchall()

    conn.close()

    rows = ""

    for a in data:
        rows += f"""
        <tr>
            <td>{a['id']}</td>
            <td>{a['name']}</td>
            <td>{a['usn']}</td>
            <td>{a['subject']}</td>
            <td>{a['attendance']}%</td>
        </tr>
        """

    return show_page(f"""
        <h2>Attendance Details</h2>
        <table>
        <tr>
            <th>ID</th><th>Name</th><th>USN</th>
            <th>Subject</th><th>Attendance</th>
        </tr>
        {rows}
        </table>
    """)


# ---------------- PERFORMANCE ANALYSIS ----------------

@app.route("/performance", methods=["GET", "POST"])
def performance():
    if request.method == "POST":
        usn = request.form["usn"]

        conn = get_db()

        marks_data = conn.execute(
            "SELECT AVG(marks) AS avg_marks FROM marks WHERE usn=?",
            (usn,)
        ).fetchone()

        attendance_data = conn.execute(
            "SELECT AVG(attendance) AS avg_attendance "
            "FROM attendance WHERE usn=?",
            (usn,)
        ).fetchone()

        conn.close()

        if marks_data["avg_marks"] is None:
            return show_page("<h2>No marks found for this USN.</h2>")

        avg_marks = round(float(marks_data["avg_marks"]), 2)

        avg_attendance = round(
            float(attendance_data["avg_attendance"] or 0), 2
        )

        return show_page(f"""
            <h2>Performance Analysis</h2>
            <p>USN: {usn}</p>
            <p>Average Marks: {avg_marks}</p>
            <p>Average Attendance: {avg_attendance}%</p>
        """)

    return show_page("""
    <h2>Performance Analysis</h2>
    <form method="POST">
        <input name="usn" placeholder="Enter Student USN" required>
        <button type="submit">Analyze Performance</button>
    </form>
    """)


# ---------------- AI PREDICTION ----------------

@app.route("/ai_prediction", methods=["GET", "POST"])
def ai_prediction():
    if request.method == "POST":
        usn = request.form["usn"]

        conn = get_db()

        marks_data = conn.execute(
            "SELECT AVG(marks) AS avg_marks FROM marks WHERE usn=?",
            (usn,)
        ).fetchone()

        attendance_data = conn.execute(
            "SELECT AVG(attendance) AS avg_attendance "
            "FROM attendance WHERE usn=?",
            (usn,)
        ).fetchone()

        conn.close()

        if marks_data["avg_marks"] is None:
            return show_page("<h2>No marks found for this USN.</h2>")

        avg_marks = float(marks_data["avg_marks"])

        avg_attendance = float(
            attendance_data["avg_attendance"] or 0
        )

        # Demonstration model using sample training data
        X = [
            [90, 95], [80, 85], [75, 80],
            [40, 45], [35, 50], [50, 40],
            [65, 70], [55, 60]
        ]

        y = [
            "Good Performance", "Good Performance",
            "Good Performance", "Needs Improvement",
            "Needs Improvement", "Needs Improvement",
            "Average Performance", "Average Performance"
        ]

        model = DecisionTreeClassifier(random_state=42)
        model.fit(X, y)

        prediction = model.predict(
            [[avg_marks, avg_attendance]]
        )[0]

        return show_page(f"""
            <h2>AI Performance Prediction</h2>
            <p>USN: {usn}</p>
            <p>Average Marks: {avg_marks:.2f}</p>
            <p>Average Attendance: {avg_attendance:.2f}%</p>
            <h3>Prediction: {prediction}</h3>
            <p>This is a demonstration prediction based on sample training data,
            not a validated assessment.</p>
        """)

    return show_page("""
    <h2>AI Performance Prediction</h2>
    <form method="POST">
        <input name="usn" placeholder="Enter Student USN" required>
        <button type="submit">Predict Performance</button>
    </form>
    """)


# ---------------- DASHBOARD ----------------

@app.route("/dashboard")
def dashboard():
    conn = get_db()

    students_count = conn.execute(
        "SELECT COUNT(*) AS total FROM students"
    ).fetchone()["total"]

    marks_count = conn.execute(
        "SELECT COUNT(*) AS total FROM marks"
    ).fetchone()["total"]

    attendance_count = conn.execute(
        "SELECT COUNT(*) AS total FROM attendance"
    ).fetchone()["total"]

    conn.close()

    return show_page(f"""
        <h2>Dashboard</h2>
        <h3>Total Students: {students_count}</h3>
        <h3>Total Marks Records: {marks_count}</h3>
        <h3>Total Attendance Records: {attendance_count}</h3>
    """)


# ---------------- RUN APPLICATION ----------------

if __name__ == "__main__":
    app.run(debug=True)
