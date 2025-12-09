from flask import Flask, render_template, request, redirect, session, flash
import mysql.connector
import os
import speech_recognition as sr
import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from config import Config
from pydub import AudioSegment

app = Flask(__name__)
app.secret_key = "your_super_secret_key_here"


# MySQL Database Connection

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Sonu@16808",
    database="call_summary_db"
)
cursor = db.cursor()


# Upload Folder Setup

UPLOAD_FOLDER = os.path.join(os.getcwd(), "uploads")
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

ALLOWED_EXTENSIONS = {"wav", "mp3", "ogg", "flac", "m4a"}
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS



# Audio → Text (Transcription)

def transcribe_audio(file_path):
    recognizer = sr.Recognizer()
    wav_file = file_path.rsplit(".", 1)[0] + "_converted.wav"
    sound = AudioSegment.from_file(file_path)
    sound.export(wav_file, format="wav")  # Convert to wav

    with sr.AudioFile(wav_file) as source:
        audio = recognizer.record(source)
    try:
         return recognizer.recognize_google(audio)
    except sr.UnknownValueError:
            return "Could not understand audio."
    except sr.RequestError:
        return "Google API request failed."
     
# Text Summarization (Simple)

def generate_summary(text):
    return text[:120] + " ... (summary)" if len(text) > 120 else text


# Detect Topic

def detect_topic(text):
    text = text.lower()
    if any(word in text for word in ["job", "interview", "salary", "resume"]):
        return "Job / Career"
    elif any(word in text for word in ["payment", "money", "bill", "refund", "upi"]):
        return "Payment / Finance"
    elif any(word in text for word in ["problem", "issue", "support", "help", "complaint"]):
        return "Customer Support"
    elif any(word in text for word in ["admission", "college", "course", "fees"]):
        return "Education"
    elif any(word in text for word in ["order", "delivery", "product", "return"]):
        return "E-Commerce"
    else:
        return "General Conversation"



# ROUTES


@app.route("/")
def home():
    return redirect("/login")



# Signup Page

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()

        if not username or not email or not password:
            flash("All fields are required!", "error")
            return redirect("/signup")

        cursor.execute("SELECT id FROM users WHERE username=%s OR email=%s", (username, email))
        exists = cursor.fetchone()
        if exists:
            flash("Username or Email already exists!", "error")
            return redirect("/signup")

        hashed_password = generate_password_hash(password)
        cursor.execute("INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                       (username, email, hashed_password))
        db.commit()

        flash("Signup successful! Please login.", "success")
        return redirect("/login")

    return render_template("signup.html")


# Login Page

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username_email = request.form["username"]
        password = request.form["password"]

        cursor.execute("SELECT id, username, password FROM users WHERE username=%s OR email=%s",
                       (username_email, username_email))
        user = cursor.fetchone()

        if not user:
            flash("User not found!", "error")
            return redirect("/login")

        user_id, username, hashed_password = user
        if not check_password_hash(hashed_password, password):
            flash("Incorrect password!", "error")
            return redirect("/login")

        session["user_id"] = user_id
        session["username"] = username

        return redirect("/dashboard")

    return render_template("login.html")



# Dashboard Page

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    # Fetch last 5 summaries
    cursor.execute(
        "SELECT summary_text, topic, created_at FROM summaries WHERE user_id=%s ORDER BY id DESC LIMIT 5",
        (session["user_id"],)
    )
    data = cursor.fetchall()
    summaries = [
        {"summary": row[0], "topic": row[1], "date": row[2]}
        for row in data
    ]

    return render_template(
        "dashboard.html",   # <-- this is correct
        username=session["username"],
        summaries=summaries
    )





# Upload Page

@app.route("/upload", methods=["GET", "POST"])
def upload():
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        file = request.files.get("audio")

        if not file or file.filename == "":
            flash("Please upload a valid audio file!", "error")
            return redirect("/upload")

        if not allowed_file(file.filename):
            flash("Invalid audio format!", "error")
            return redirect("/upload")

        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        file.save(file_path)

        transcript = transcribe_audio(file_path)
        summary = generate_summary(transcript)
        topic = detect_topic(transcript)

        session["transcript"] = transcript
        session["summary"] = summary
        session["topic"] = topic

        return redirect("/summary")

    return render_template("upload.html")



# Summary Page
@app.route("/summary")
def summary_page():
    if "user_id" not in session or "summary" not in session:
        return redirect("/upload")

    return render_template(
        "summary.html",
        transcript=session.get("transcript"),
        summary=session.get("summary"),
        topic=session.get("topic")
    )



# Save Summary

@app.route("/save_summary", methods=["POST"])
def save_summary():
    if "user_id" not in session:
        return redirect("/login")

    summary = request.form["summary"]
    topic = session.get("topic")
    created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        "INSERT INTO summaries (user_id, summary_text, topic, created_at) VALUES (%s, %s, %s, %s)",
        (session["user_id"], summary, topic, created_at)
    )
    db.commit()

    flash("Summary + Topic saved successfully!", "success")
    return redirect("/latest")


# Latest Summaries

@app.route("/latest")
def latest():
    if "user_id" not in session:
        return redirect("/login")

    cursor.execute(
        "SELECT summary_text, topic, created_at FROM summaries WHERE user_id=%s ORDER BY id DESC LIMIT 5",
        (session["user_id"],)
    )
    data = cursor.fetchall()
    summaries = [{"summary": row[0], "topic": row[1], "date": row[2]} for row in data]

    return render_template("latest.html", summaries=summaries)



# Logout

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")



if __name__ == "__main__":
    app.run(debug=True)


