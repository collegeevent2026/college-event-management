"""
College Event Management System
--------------------------------
Single-file app: Events, Venues, Attendance.
Database: SQLite (built into Python, no setup needed).

HOW TO RUN:
  1. Install Flask once:   pip install flask
  2. Open this file in IDLE and press F5.
  3. Your browser opens at http://127.0.0.1:5000
"""

import sqlite3
import webbrowser
import threading
from datetime import datetime
from flask import Flask, request, redirect, url_for, render_template_string, flash, g

APP_TITLE = "College Event Management"
DB_PATH = "/tmp/college_events.db"

app = Flask(__name__)
app.secret_key = "change-this-secret-key"


# ---------- Database helpers ----------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS venues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            location TEXT,
            capacity INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            organizer TEXT,
            event_date TEXT NOT NULL,
            start_time TEXT,
            description TEXT,
            venue_id INTEGER,
            FOREIGN KEY (venue_id) REFERENCES venues(id) ON DELETE SET NULL
        );
        CREATE TABLE IF NOT EXISTS attendees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            roll_no TEXT NOT NULL UNIQUE,
            department TEXT,
            email TEXT
        );
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            attendee_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'Present',
            marked_at TEXT,
            UNIQUE (event_id, attendee_id),
            FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
            FOREIGN KEY (attendee_id) REFERENCES attendees(id) ON DELETE CASCADE
        );
    """)
    db.commit()
    db.close()


# ---------- Page template ----------

PAGE = """
<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>{{ title }}</title>
<style>
  body { font-family: Arial, sans-serif; margin: 0; background: #f4f6fb; color: #222; }
  header { background: #1f3a68; color: white; padding: 14px 24px; }
  header h1 { margin: 0; font-size: 22px; }
  nav { background: #2b4f8a; padding: 0 24px; }
  nav a { color: white; text-decoration: none; display: inline-block; padding: 10px 14px; }
  nav a:hover { background: #1f3a68; }
  .container { padding: 24px; max-width: 1100px; margin: auto; }
  .card { background: white; border-radius: 8px; padding: 18px; margin-bottom: 20px;
          box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
  table { width: 100%; border-collapse: collapse; margin-top: 10px; }
  th, td { padding: 8px 10px; border-bottom: 1px solid #ddd; text-align: left; font-size: 14px; }
  th { background: #e8edf7; }
  input, select, textarea { padding: 7px; margin: 4px 0 10px 0; width: 100%; box-sizing: border-box;
          border: 1px solid #bbb; border-radius: 4px; }
  .row { display: flex; gap: 16px; flex-wrap: wrap; }
  .row > div { flex: 1; min-width: 200px; }
  button, .btn { background: #1f3a68; color: white; border: none; padding: 8px 14px;
          border-radius: 4px; cursor: pointer; text-decoration: none; font-size: 14px; }
  .btn-red { background: #b03a2e; }
  .btn-green { background: #2e7d32; }
  .flash { background: #e6f4ea; border-left: 4px solid #2e7d32; padding: 10px; margin-bottom: 16px; }
  .stat { display: inline-block; background: #e8edf7; padding: 14px 20px; border-radius: 8px;
          margin-right: 12px; margin-bottom: 12px; }
  .stat b { font-size: 24px; display: block; }
  .small { font-size: 12px; color: #666; }
</style>
</head>
<body>
<header><h1>{{ title }}</h1></header>
<nav>
  <a href="{{ url_for('dashboard') }}">Dashboard</a>
  <a href="{{ url_for('events') }}">Events</a>
  <a href="{{ url_for('venues') }}">Venues</a>
  <a href="{{ url_for('attendees') }}">Students</a>
  <a href="{{ url_for('attendance') }}">Attendance</a>
</nav>
<div class="container">
  {% with messages = get_flashed_messages() %}
    {% for m in messages %}<div class="flash">{{ m }}</div>{% endfor %}
  {% endwith %}
  {{ body|safe }}
</div>
</body>
</html>
"""


def render_page(body_html, **ctx):
    body = render_template_string(body_html, **ctx)
    return render_template_string(PAGE, title=APP_TITLE, body=body)


# ---------- Dashboard ----------

@app.route("/")
def dashboard():
    db = get_db()
    counts = {
        "events": db.execute("SELECT COUNT(*) FROM events").fetchone()[0],
        "venues": db.execute("SELECT COUNT(*) FROM venues").fetchone()[0],
        "students": db.execute("SELECT COUNT(*) FROM attendees").fetchone()[0],
        "present": db.execute("SELECT COUNT(*) FROM attendance WHERE status='Present'").fetchone()[0],
    }
    upcoming = db.execute("""
        SELECT e.id, e.title, e.event_date, e.start_time, v.name AS venue
        FROM events e LEFT JOIN venues v ON e.venue_id = v.id
        ORDER BY e.event_date, e.start_time
        LIMIT 8
    """).fetchall()
    body = """
    <div class="card">
      <div class="stat"><b>{{ c.events }}</b>Events</div>
      <div class="stat"><b>{{ c.venues }}</b>Venues</div>
      <div class="stat"><b>{{ c.students }}</b>Students</div>
      <div class="stat"><b>{{ c.present }}</b>Attendance records (present)</div>
    </div>
    <div class="card">
      <h3>Upcoming / Recent Events</h3>
      {% if upcoming %}
      <table>
        <tr><th>Title</th><th>Date</th><th>Time</th><th>Venue</th></tr>
        {% for e in upcoming %}
        <tr><td>{{ e.title }}</td><td>{{ e.event_date }}</td><td>{{ e.start_time or '' }}</td>
            <td>{{ e.venue or '-' }}</td></tr>
        {% endfor %}
      </table>
      {% else %}<p>No events yet. Start by adding a venue, then an event.</p>{% endif %}
    </div>
    """
    return render_page(body, c=counts, upcoming=upcoming)


# ---------- Venues ----------

@app.route("/venues", methods=["GET", "POST"])
def venues():
    db = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        location = request.form.get("location", "").strip()
        capacity = request.form.get("capacity", "0") or "0"
        if not name:
            flash("Venue name is required.")
        else:
            db.execute("INSERT INTO venues (name, location, capacity) VALUES (?,?,?)",
                       (name, location, int(capacity)))
            db.commit()
            flash("Venue added.")
        return redirect(url_for("venues"))

    rows = db.execute("SELECT * FROM venues ORDER BY name").fetchall()
    body = """
    <div class="card">
      <h3>Add Venue</h3>
      <form method="post">
        <div class="row">
          <div><label>Venue name</label><input name="name" required></div>
          <div><label>Location</label><input name="location"></div>
          <div><label>Capacity</label><input name="capacity" type="number" min="0" value="0"></div>
        </div>
        <button type="submit">Save Venue</button>
      </form>
    </div>
    <div class="card">
      <h3>All Venues</h3>
      <table>
        <tr><th>ID</th><th>Name</th><th>Location</th><th>Capacity</th><th></th></tr>
        {% for v in rows %}
        <tr><td>{{ v.id }}</td><td>{{ v.name }}</td><td>{{ v.location or '' }}</td><td>{{ v.capacity }}</td>
            <td><a class="btn btn-red" href="{{ url_for('delete_venue', venue_id=v.id) }}"
                   onclick="return confirm('Delete this venue?')">Delete</a></td></tr>
        {% else %}
        <tr><td colspan="5">No venues yet.</td></tr>
        {% endfor %}
      </table>
    </div>
    """
    return render_page(body, rows=rows)


@app.route("/venues/<int:venue_id>/delete")
def delete_venue(venue_id):
    db = get_db()
    db.execute("DELETE FROM venues WHERE id=?", (venue_id,))
    db.commit()
    flash("Venue deleted.")
    return redirect(url_for("venues"))


# ---------- Events ----------

@app.route("/events", methods=["GET", "POST"])
def events():
    db = get_db()
    if request.method == "POST":
        title = request.form["title"].strip()
        if not title:
            flash("Event title is required.")
        else:
            venue_id = request.form.get("venue_id") or None
            db.execute("""INSERT INTO events (title, organizer, event_date, start_time, description, venue_id)
                          VALUES (?,?,?,?,?,?)""",
                       (title,
                        request.form.get("organizer", "").strip(),
                        request.form["event_date"],
                        request.form.get("start_time", ""),
                        request.form.get("description", "").strip(),
                        venue_id))
            db.commit()
            flash("Event created.")
        return redirect(url_for("events"))

    venue_list = db.execute("SELECT * FROM venues ORDER BY name").fetchall()
    rows = db.execute("""
        SELECT e.*, v.name AS venue_name,
               (SELECT COUNT(*) FROM attendance a WHERE a.event_id = e.id AND a.status='Present') AS present_count
        FROM events e LEFT JOIN venues v ON e.venue_id = v.id
        ORDER BY e.event_date DESC, e.start_time
    """).fetchall()
    today = datetime.now().strftime("%Y-%m-%d")
    body = """
    <div class="card">
      <h3>Create Event</h3>
      <form method="post">
        <div class="row">
          <div><label>Event title</label><input name="title" required></div>
          <div><label>Organizer / Club</label><input name="organizer"></div>
        </div>
        <div class="row">
          <div><label>Date</label><input name="event_date" type="date" value="{{ today }}" required></div>
          <div><label>Start time</label><input name="start_time" type="time"></div>
          <div><label>Venue</label>
            <select name="venue_id">
              <option value="">-- none --</option>
              {% for v in venue_list %}<option value="{{ v.id }}">{{ v.name }}</option>{% endfor %}
            </select>
          </div>
        </div>
        <label>Description</label>
        <textarea name="description" rows="3"></textarea>
        <button type="submit">Create Event</button>
      </form>
    </div>
    <div class="card">
      <h3>All Events</h3>
      <table>
        <tr><th>Title</th><th>Date</th><th>Time</th><th>Venue</th><th>Organizer</th><th>Present</th><th></th></tr>
        {% for e in rows %}
        <tr>
          <td>{{ e.title }}</td><td>{{ e.event_date }}</td><td>{{ e.start_time or '' }}</td>
          <td>{{ e.venue_name or '-' }}</td><td>{{ e.organizer or '' }}</td><td>{{ e.present_count }}</td>
          <td>
            <a class="btn" href="{{ url_for('mark_attendance', event_id=e.id) }}">Attendance</a>
            <a class="btn btn-red" href="{{ url_for('delete_event', event_id=e.id) }}"
               onclick="return confirm('Delete this event?')">Delete</a>
          </td>
        </tr>
        {% else %}
        <tr><td colspan="7">No events yet.</td></tr>
        {% endfor %}
      </table>
    </div>
    """
    return render_page(body, rows=rows, venue_list=venue_list, today=today)


@app.route("/events/<int:event_id>/delete")
def delete_event(event_id):
    db = get_db()
    db.execute("DELETE FROM events WHERE id=?", (event_id,))
    db.commit()
    flash("Event deleted.")
    return redirect(url_for("events"))


# ---------- Students (attendees) ----------

@app.route("/students", methods=["GET", "POST"])
def attendees():
    db = get_db()
    if request.method == "POST":
        name = request.form["name"].strip()
        roll = request.form["roll_no"].strip()
        if not name or not roll:
            flash("Name and roll number are required.")
        else:
            try:
                db.execute("INSERT INTO attendees (name, roll_no, department, email) VALUES (?,?,?,?)",
                           (name, roll, request.form.get("department", "").strip(),
                            request.form.get("email", "").strip()))
                db.commit()
                flash("Student added.")
            except sqlite3.IntegrityError:
                flash("That roll number already exists.")
        return redirect(url_for("attendees"))

    rows = db.execute("SELECT * FROM attendees ORDER BY name").fetchall()
    body = """
    <div class="card">
      <h3>Add Student</h3>
      <form method="post">
        <div class="row">
          <div><label>Full name</label><input name="name" required></div>
          <div><label>Roll number</label><input name="roll_no" required></div>
          <div><label>Department</label><input name="department"></div>
          <div><label>Email</label><input name="email" type="email"></div>
        </div>
        <button type="submit">Add Student</button>
      </form>
    </div>
    <div class="card">
      <h3>All Students</h3>
      <table>
        <tr><th>Roll No</th><th>Name</th><th>Department</th><th>Email</th><th></th></tr>
        {% for s in rows %}
        <tr><td>{{ s.roll_no }}</td><td>{{ s.name }}</td><td>{{ s.department or '' }}</td>
            <td>{{ s.email or '' }}</td>
            <td><a class="btn btn-red" href="{{ url_for('delete_attendee', attendee_id=s.id) }}"
                   onclick="return confirm('Delete this student?')">Delete</a></td></tr>
        {% else %}
        <tr><td colspan="5">No students yet.</td></tr>
        {% endfor %}
      </table>
    </div>
    """
    return render_page(body, rows=rows)


@app.route("/students/<int:attendee_id>/delete")
def delete_attendee(attendee_id):
    db = get_db()
    db.execute("DELETE FROM attendees WHERE id=?", (attendee_id,))
    db.commit()
    flash("Student deleted.")
    return redirect(url_for("attendees"))


# ---------- Attendance ----------

@app.route("/attendance")
def attendance():
    """Overview: pick an event to mark attendance for."""
    db = get_db()
    rows = db.execute("""
        SELECT e.id, e.title, e.event_date, v.name AS venue_name,
               (SELECT COUNT(*) FROM attendance a WHERE a.event_id=e.id AND a.status='Present') AS present,
               (SELECT COUNT(*) FROM attendance a WHERE a.event_id=e.id AND a.status='Absent') AS absent
        FROM events e LEFT JOIN venues v ON e.venue_id = v.id
        ORDER BY e.event_date DESC
    """).fetchall()
    body = """
    <div class="card">
      <h3>Attendance by Event</h3>
      <table>
        <tr><th>Event</th><th>Date</th><th>Venue</th><th>Present</th><th>Absent</th><th></th></tr>
        {% for e in rows %}
        <tr><td>{{ e.title }}</td><td>{{ e.event_date }}</td><td>{{ e.venue_name or '-' }}</td>
            <td>{{ e.present }}</td><td>{{ e.absent }}</td>
            <td><a class="btn" href="{{ url_for('mark_attendance', event_id=e.id) }}">Mark / View</a></td></tr>
        {% else %}
        <tr><td colspan="6">Create an event first.</td></tr>
        {% endfor %}
      </table>
    </div>
    """
    return render_page(body, rows=rows)


@app.route("/attendance/<int:event_id>", methods=["GET", "POST"])
def mark_attendance(event_id):
    db = get_db()
    event = db.execute("""
        SELECT e.*, v.name AS venue_name, v.capacity AS venue_capacity
        FROM events e LEFT JOIN venues v ON e.venue_id = v.id WHERE e.id=?""", (event_id,)).fetchone()
    if event is None:
        flash("Event not found.")
        return redirect(url_for("events"))

    if request.method == "POST":
        students = db.execute("SELECT id FROM attendees").fetchall()
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        for s in students:
            status = request.form.get(f"status_{s['id']}", "Absent")
            db.execute("""
                INSERT INTO attendance (event_id, attendee_id, status, marked_at)
                VALUES (?,?,?,?)
                ON CONFLICT(event_id, attendee_id)
                DO UPDATE SET status=excluded.status, marked_at=excluded.marked_at
            """, (event_id, s["id"], status, now))
        db.commit()
        flash("Attendance saved.")
        return redirect(url_for("mark_attendance", event_id=event_id))

    students = db.execute("""
        SELECT s.id, s.roll_no, s.name, s.department,
               COALESCE(a.status, '') AS status
        FROM attendees s
        LEFT JOIN attendance a ON a.attendee_id = s.id AND a.event_id = ?
        ORDER BY s.name""", (event_id,)).fetchall()

    present_n = sum(1 for s in students if s["status"] == "Present")
    over_capacity = (event["venue_capacity"] or 0) and present_n > event["venue_capacity"]

    body = """
    <div class="card">
      <h3>{{ event.title }}</h3>
      <p><b>Date:</b> {{ event.event_date }} {{ event.start_time or '' }} &nbsp;
         <b>Venue:</b> {{ event.venue_name or '-' }}
         {% if event.venue_capacity %}(capacity {{ event.venue_capacity }}){% endif %}
         &nbsp; <b>Organizer:</b> {{ event.organizer or '-' }}</p>
      {% if over_capacity %}
        <p style="color:#b03a2e"><b>Warning:</b> present count exceeds venue capacity.</p>
      {% endif %}
      <p><b>Present:</b> {{ present_n }} / {{ students|length }} students</p>
    </div>
    <div class="card">
      <h3>Mark Attendance</h3>
      {% if students %}
      <form method="post">
        <table>
          <tr><th>Roll No</th><th>Name</th><th>Department</th><th>Status</th></tr>
          {% for s in students %}
          <tr>
            <td>{{ s.roll_no }}</td><td>{{ s.name }}</td><td>{{ s.department or '' }}</td>
            <td>
              <select name="status_{{ s.id }}">
                <option value="Present" {% if s.status=='Present' %}selected{% endif %}>Present</option>
                <option value="Absent" {% if s.status in ['Absent',''] %}selected{% endif %}>Absent</option>
                <option value="Late" {% if s.status=='Late' %}selected{% endif %}>Late</option>
              </select>
            </td>
          </tr>
          {% endfor %}
        </table>
        <br><button class="btn-green" type="submit">Save Attendance</button>
      </form>
      {% else %}
        <p>No students yet. <a href="{{ url_for('attendees') }}">Add students</a> first.</p>
      {% endif %}
    </div>
    """
    return render_page(body, event=event, students=students,
                       present_n=present_n, over_capacity=over_capacity)


# ---------- Start ----------

def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000/")


if __name__ == "__main__":
    init_db()
    threading.Timer(1.0, open_browser).start()
    app.run(host="127.0.0.1", port=5000, debug=False)
