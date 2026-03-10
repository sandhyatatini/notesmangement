from flask import Flask, render_template, redirect, url_for, request, session, flash
import random
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
from database import db
import bcrypt

app = Flask(__name__)
app.secret_key = "notes@22"

s = URLSafeTimedSerializer(app.secret_key)

SMTP_EMAIL = "sandhyatatini58@gmail.com"
SMTP_PASSWORD = "ffbp iflu wdpm bdad"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587


# ---------------- EMAIL ----------------
def send_email(subject, receiver, body):
    try:
        msg = MIMEMultipart()
        msg["From"] = SMTP_EMAIL
        msg["To"] = receiver
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain"))

        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(SMTP_EMAIL, SMTP_PASSWORD)
        server.sendmail(SMTP_EMAIL, receiver, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print("Email Error:", e)
        return False


def generate_otp():
    return str(random.randint(100000, 999999))


# ---------------- HOME ----------------
@app.route("/")
def home():
    return redirect(url_for("login"))


# ---------------- REGISTER ----------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        uname = request.form["uname"]
        email = request.form["email"]
        password = bcrypt.hashpw(
            request.form["password"].encode(),
            bcrypt.gensalt()
        ).decode()

        cur = db.cursor()
        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        if cur.fetchone():
            flash("Email already exists")
            return redirect(url_for("register"))

        cur.execute(
            "INSERT INTO users(username,email,password) VALUES(%s,%s,%s)",
            (uname, email, password)
        )
        db.commit()
        return redirect(url_for("login"))

    return render_template("register.html")


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT id, username, password FROM users WHERE email=%s", (email,)
        )
        user = cur.fetchone()

        if user and bcrypt.checkpw(password.encode(), user["password"].encode()):
            session["otp"] = generate_otp()
            session["user_id"] = user["id"]
            session["email"] = email

            send_email(
                "OTP Verification",
                email,
                f"Hello {user['username']},\nYour OTP is: {session['otp']}"
            )
            return redirect(url_for("verify"))

        flash("Invalid Email or Password")

    return render_template("login.html")


# ---------------- OTP VERIFY ----------------
@app.route("/verify", methods=["GET", "POST"])
def verify():
    if request.method == "POST":
        if request.form["otp"] == session.get("otp"):
            session.pop("otp")
            session["logged_in"] = True
            return redirect(url_for("dashboard"))
        flash("Invalid OTP")

    return render_template("otpverify.html")


# ---------------- DASHBOARD ----------------
@app.route("/dashboard")
def dashboard():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    cur = db.cursor(dictionary=True)

    # ✅ Fetch username from DB (FIXES Welcome None)
    cur.execute("SELECT username FROM users WHERE id=%s", (session["user_id"],))
    user = cur.fetchone()

    cur.execute("""
        SELECT id, content, created_at 
        FROM notes 
        WHERE user_id=%s 
        ORDER BY id DESC
    """, (session["user_id"],))
    notes = cur.fetchall()

    return render_template(
        "dashboard.html",
        username=user["username"],
        notes=notes
    )


# ---------------- CREATE NOTE ----------------
@app.route("/createnote", methods=["POST"])
def createnote():
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    cur = db.cursor()
    cur.execute(
        "INSERT INTO notes(user_id, content) VALUES(%s,%s)",
        (session["user_id"], request.form["content"])
    )
    db.commit()
    return redirect(url_for("dashboard"))


# ---------------- EDIT NOTE ----------------
@app.route("/editnote/<int:id>", methods=["GET", "POST"])
def editnote(id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    cur = db.cursor(dictionary=True)

    if request.method == "POST":
        cur.execute(
            "UPDATE notes SET content=%s WHERE id=%s AND user_id=%s",
            (request.form["content"], id, session["user_id"])
        )
        db.commit()
        return redirect(url_for("dashboard"))

    cur.execute(
        "SELECT * FROM notes WHERE id=%s AND user_id=%s",
        (id, session["user_id"])
    )
    note = cur.fetchone()

    return render_template("editnote.html", note=note)


# ---------------- DELETE NOTE ----------------
@app.route("/deletenote/<int:id>")
def deletenote(id):
    if not session.get("logged_in"):
        return redirect(url_for("login"))

    cur = db.cursor()
    cur.execute(
        "DELETE FROM notes WHERE id=%s AND user_id=%s",
        (id, session["user_id"])
    )
    db.commit()
    return redirect(url_for("dashboard"))


# ---------------- LOGOUT ----------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)

