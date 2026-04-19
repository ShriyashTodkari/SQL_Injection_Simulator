from flask import Flask, render_template, request, redirect, url_for, session, send_file
from fpdf import FPDF
import atexit, os, datetime, sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

DB_PATH = os.path.join(os.path.dirname(__file__), "users.db")

# ── Database Setup ────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            role     TEXT NOT NULL,
            email    TEXT
        )
    """)
    # Seed users if table is empty
    c.execute("SELECT COUNT(*) FROM users")
    if c.fetchone()[0] == 0:
        c.executemany("INSERT INTO users (username, password, role, email) VALUES (?,?,?,?)", [
            ("admin", "admin123", "admin", "admin@example.com"),
            ("user",  "user123",  "user",  "user@example.com"),
            ("john",  "john123",  "user",  "john@example.com"),
        ])
    conn.commit()
    conn.close()

init_db()

# ── Activity Log ──────────────────────────────────────────────
activity_log = []

def log(event, detail=""):
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {"time": timestamp, "event": event, "detail": detail}
    activity_log.append(entry)
    print(f"[LOG] {timestamp} | {event} | {detail}")

# ── Save report on server shutdown ───────────────────────────
def save_report():
    if not activity_log:
        return
    timestamp  = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    reports_dir = os.path.join(os.path.dirname(__file__), "reports")
    os.makedirs(reports_dir, exist_ok=True)

    txt_path = os.path.join(reports_dir, f"report_{timestamp}.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("=" * 60 + "\n")
        f.write("       FLASK APP - SESSION ACTIVITY REPORT\n")
        f.write("=" * 60 + "\n")
        f.write(f"Generated : {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Total Events: {len(activity_log)}\n")
        f.write("=" * 60 + "\n\n")
        for i, e in enumerate(activity_log, 1):
            f.write(f"{i}. [{e['time']}] {e['event']}\n")
            if e['detail']:
                f.write(f"   Detail: {e['detail']}\n")
            f.write("\n")

    pdf_path = os.path.join(reports_dir, f"report_{timestamp}.pdf")
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_fill_color(102, 126, 234)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 12, "Flask App - Session Activity Report", fill=True, ln=True, align="C")
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 6, f"Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
    pdf.cell(0, 6, f"Total Events: {len(activity_log)}", ln=True)
    pdf.ln(6)
    pdf.set_font("Helvetica", "B", 10)
    pdf.set_fill_color(230, 230, 250)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(10, 8, "#",      border=1, fill=True)
    pdf.cell(50, 8, "Time",   border=1, fill=True)
    pdf.cell(60, 8, "Event",  border=1, fill=True)
    pdf.cell(70, 8, "Detail", border=1, fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for i, e in enumerate(activity_log, 1):
        fill = i % 2 == 0
        pdf.set_fill_color(245, 245, 255) if fill else pdf.set_fill_color(255, 255, 255)
        pdf.cell(10, 7, str(i),           border=1, fill=fill)
        pdf.cell(50, 7, e["time"],        border=1, fill=fill)
        pdf.cell(60, 7, e["event"],       border=1, fill=fill)
        pdf.cell(70, 7, e["detail"][:35], border=1, fill=fill)
        pdf.ln()
    pdf.output(pdf_path)
    print(f"\n✅ Reports saved:\n   TXT → {txt_path}\n   PDF → {pdf_path}\n")

atexit.register(save_report)

# ── Routes ────────────────────────────────────────────────────
@app.route("/")
def home():
    return redirect(url_for("login"))

# ── Normal (safe) login using SQLite ─────────────────────────
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        # SAFE: parameterised query
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
        user = c.fetchone()
        conn.close()
        if user:
            session["username"] = user[1]
            session["role"]     = user[3]
            log("LOGIN SUCCESS", f"User: {user[1]} | Role: {user[3]}")
            return redirect(url_for("dashboard"))
        else:
            log("LOGIN FAILED", f"Username attempted: {username}")
            return render_template("login.html", error="Invalid credentials")
    log("PAGE VISIT", "Login page loaded")
    return render_template("login.html")

# ── SQL Injection vulnerable login ───────────────────────────
@app.route("/sqli", methods=["GET", "POST"])
def sqli():
    result   = None
    query    = None
    error    = None
    success  = False

    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # ❌ VULNERABLE: string concatenation — never do this in real apps!
        query = f"SELECT * FROM users WHERE username='{username}' AND password='{password}'"
        log("SQL INJECTION ATTEMPT", f"Query: {query}")

        try:
            conn = sqlite3.connect(DB_PATH)
            c    = conn.cursor()
            c.execute(query)
            rows = c.fetchall()
            conn.close()
            if rows:
                success = True
                result  = rows
                log("SQLI RESULT", f"Rows returned: {len(rows)}")
            else:
                error = "No matching user found."
        except Exception as e:
            error = f"DB Error: {str(e)}"
            log("SQLI ERROR", str(e))

    return render_template("sqli.html", result=result, query=query,
                           error=error, success=success)

@app.route("/dashboard")
def dashboard():
    if "username" in session:
        log("PAGE VISIT", f"Dashboard accessed by: {session['username']}")
        return render_template("dashboard.html", user=session["username"])
    return redirect(url_for("login"))

@app.route("/hidden_admin_panel_786")
def admin():
    user = session.get("username", "UNAUTHENTICATED")
    log("ADMIN PANEL ACCESS", f"Accessed by: {user}")
    return render_template("admin.html")

@app.route("/logout")
def logout():
    user = session.get("username", "unknown")
    log("LOGOUT", f"User: {user}")
    session.clear()
    return redirect(url_for("login"))

@app.route("/download/txt")
def download_txt():
    if "username" not in session or session.get("role") != "admin":
        return "Access Denied", 403
    save_report()
    reports_dir = os.path.join(os.path.dirname(__file__), "reports")
    files = sorted([f for f in os.listdir(reports_dir) if f.endswith(".txt")])
    if not files:
        return "No report available yet.", 404
    log("REPORT DOWNLOAD", f"TXT downloaded by: {session['username']}")
    return send_file(os.path.join(reports_dir, files[-1]), as_attachment=True)

@app.route("/download/pdf")
def download_pdf():
    if "username" not in session or session.get("role") != "admin":
        return "Access Denied", 403
    save_report()
    reports_dir = os.path.join(os.path.dirname(__file__), "reports")
    files = sorted([f for f in os.listdir(reports_dir) if f.endswith(".pdf")])
    if not files:
        return "No report available yet.", 404
    log("REPORT DOWNLOAD", f"PDF downloaded by: {session['username']}")
    return send_file(os.path.join(reports_dir, files[-1]), as_attachment=True)

if __name__ == "__main__":
    log("SERVER START", "Flask server started")
    app.run(debug=True)
