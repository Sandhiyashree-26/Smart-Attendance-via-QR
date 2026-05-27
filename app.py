from flask import Flask, render_template, request, redirect, url_for, flash
import os
import json
import qrcode
import cv2
from datetime import datetime

app = Flask(__name__)
app.secret_key = "smartattendance_secret"

STUDENTS_FILE = "data/students.json"
ATTENDANCE_FILE = "data/attendance.json"
QR_FOLDER = "static/qr_codes"

os.makedirs("data", exist_ok=True)
os.makedirs(QR_FOLDER, exist_ok=True)

if not os.path.exists(STUDENTS_FILE):
    with open(STUDENTS_FILE, "w") as f:
        json.dump([], f)

if not os.path.exists(ATTENDANCE_FILE):
    with open(ATTENDANCE_FILE, "w") as f:
        json.dump([], f)

def load_json(path):
    with open(path, "r") as f:
        return json.load(f)

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=4)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    qr_file = None

    if request.method == "POST":
        student_id = request.form["student_id"]
        name = request.form["name"]
        dept = request.form["dept"]
        year = request.form["year"]

        students = load_json(STUDENTS_FILE)

        for student in students:
            if student["student_id"] == student_id:
                flash("Student ID already exists")
                return render_template("register.html", qr_file=None)

        student_data = {
            "student_id": student_id,
            "name": name,
            "dept": dept,
            "year": year
        }

        students.append(student_data)
        save_json(STUDENTS_FILE, students)

        qr_filename = f"{student_id}.png"
        qr_path = os.path.join(QR_FOLDER, qr_filename)

        qr = qrcode.make(student_id)
        qr.save(qr_path)

        flash("Student registered and QR generated successfully")
        qr_file = qr_filename

        return render_template("register.html", qr_file=qr_file)

    return render_template("register.html", qr_file=qr_file)

@app.route("/attendance")
def attendance():
    return render_template("attendance.html")

@app.route("/start_scan")
def start_scan():
    students = load_json(STUDENTS_FILE)
    attendance_logs = load_json(ATTENDANCE_FILE)

    cap = cv2.VideoCapture(0)
    detector = cv2.QRCodeDetector()

    scanned = False
    message = "Press Q to quit"

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        data, bbox, _ = detector.detectAndDecode(frame)

        if data:
            student_id = data.strip()
            student = next((s for s in students if s["student_id"] == student_id), None)

            if student:
                today = datetime.now().strftime("%Y-%m-%d")
                time_now = datetime.now().strftime("%H:%M:%S")

                already_marked = any(
                    log["student_id"] == student_id and log["date"] == today
                    for log in attendance_logs
                )

                if not already_marked:
                    attendance_logs.append({
                        "student_id": student["student_id"],
                        "name": student["name"],
                        "dept": student["dept"],
                        "year": student["year"],
                        "date": today,
                        "time": time_now,
                        "status": "Present"
                    })
                    save_json(ATTENDANCE_FILE, attendance_logs)
                    message = f"Attendance marked for {student['name']}"
                else:
                    message = f"{student['name']} already marked today"

            else:
                message = "Student not found"

            scanned = True

        cv2.putText(frame, message, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
        cv2.imshow("QR Attendance Scanner", frame)

        key = cv2.waitKey(1)
        if key == ord("q") or scanned:
            break

    cap.release()
    cv2.destroyAllWindows()

    flash(message)
    return redirect(url_for("logs"))

@app.route("/logs")
def logs():
    logs = load_json(ATTENDANCE_FILE)
    return render_template("logs.html", logs=logs)

@app.route("/admin")
def admin():
    students = load_json(STUDENTS_FILE)
    return render_template("admin.html", students=students)

@app.route("/accounts")
def accounts():
    students = load_json(STUDENTS_FILE)
    return render_template("accounts.html", students=students)

if __name__ == "__main__":
    app.run(debug=True)