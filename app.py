import db
import time

from flask import Flask, render_template, request, session, redirect, send_file, url_for, flash
import sqlite3, os

from email_service import send_ticket_email

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter

import random
import string

def generate_ticket_id(length=6):
    return "TKT" + ''.join(random.choices(string.digits, k=length))


app = Flask(__name__)
app.secret_key = "supersecretkey"   # change later

DB_NAME = "database.db"

def generate_pdf(ticket_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("SELECT user_id, event_id FROM bookings WHERE ticket_id=?", (ticket_id,))
    b = cur.fetchone()

    if not b:
        conn.close()
        return None

    user_id = b[0]
    event_id = b[1]

    # get user
    cur.execute("SELECT name FROM users WHERE id=?", (user_id,))
    user = cur.fetchone()

    # get event
    cur.execute("SELECT title, date FROM events WHERE id=?", (event_id,))
    event = cur.fetchone()

    conn.close()

    filename = f"ticket_{ticket_id}.pdf"
    path = os.path.join("static", filename)

    c = canvas.Canvas(path, pagesize=letter)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(180, 780, "EventBook - TICKET")

    c.setFont("Helvetica", 12)
    c.drawString(100, 740, f"Ticket ID : {ticket_id}")
    c.drawString(100, 720, f"User      : {user[0]}")
    c.drawString(100, 700, f"Event     : {event[0]}")
    c.drawString(100, 680, f"Date      : {event[1]}")

    c.save()
    return path      # important


def create_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            email TEXT UNIQUE,
            password TEXT,
            role TEXT
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            description TEXT,
            date TEXT,
            location TEXT,
            seats INTEGER,
            organizer_id INTEGER,
            status TEXT
        )
    """)


    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            event_id INTEGER,
            ticket_id TEXT
        )
    """)

    conn.commit()
    conn.close()


@app.route("/")
def home():
    return render_template("index.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["fullname"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match"

        role = request.form["role"]

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()

        cur.execute("INSERT INTO users (name, email, password, role) VALUES (?,?,?,?)",
                    (name, email, password, role))
        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect(DB_NAME)
        cur = conn.cursor()
        cur.execute("SELECT id, role FROM users WHERE email=? AND password=?", (email, password))
        user = cur.fetchone()
        conn.close()

        if user:
            session["user_id"] = user[0]
            session["role"] = user[1]
            session["email"] = email

            # redirect based on role
            if user[1] == "user":
                return redirect("/user/home")
            elif user[1] == "organizer":
                return redirect("/organizer/home")  # check your organizer url name
            elif user[1] == "admin":
                return redirect("/admin/home")

            return redirect("/")   # fallback (just in case)

        return render_template("login.html", error="Invalid Credentials")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route('/user/home')
def user_home():
    events = db.get_all_approved_events()

    # DEBUG ONLY
    if events:
        print("First Event:", events[0])
    else:
        print("No events available")

    return render_template('user_home.html', events=events)





@app.route("/organizer/home")
def organizer_home():
    if session.get("role") != "organizer":
        return redirect("/login")

    organizer_id = session.get("user_id")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM events WHERE organizer_id=?", (organizer_id,))
    total_events = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM bookings
        JOIN events ON bookings.event_id = events.id
        WHERE events.organizer_id=?
    """, (organizer_id,))
    total_bookings = cur.fetchone()[0]

    total_tickets = total_bookings  # same as bookings count

    conn.close()

    return render_template("organizer_home.html",
                           total_events=total_events,
                           total_bookings=total_bookings,
                           total_tickets=total_tickets)


@app.route("/admin/home")
def admin_home():
    if session.get("role") != "admin":
        return "Not Authorized"

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM events WHERE status='pending'")
    pending = cur.fetchall()

    cur.execute("SELECT * FROM events")
    all_events = cur.fetchall()
    conn.close()

    return render_template("admin_home.html", pending=pending, all_events=all_events)



@app.route("/admin/events")
def admin_events():
    if session.get("role") != "admin":
        return redirect("/login")
    events = db.get_all_events()
    return render_template("admin_events.html", events=events)

@app.route("/approve/<int:event_id>")
def approve(event_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE events SET status='Approved' WHERE id=?", (event_id,))
    conn.commit()
    conn.close()
    flash("Event Approved Successfully!", "success")
    return redirect("/admin/home")


@app.route("/reject/<int:event_id>")
def reject(event_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE events SET status='Rejected' WHERE id=?", (event_id,))
    conn.commit()
    conn.close()
    flash("Event Rejected!", "danger")
    return redirect("/admin/home")


@app.route("/organizer/create_event", methods=["GET"])
def create_event_page():
    if session.get("role") != "organizer":
        return redirect("/login")
    return render_template("create_event.html")


@app.route("/organizer/create_event", methods=["POST"])
def create_event():
    if session.get("role") != "organizer":
        return redirect("/login")

    title = request.form['title']
    description = request.form['description']
    date = request.form['date']
    location = request.form['location']
    seats = request.form['seats']

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO events (title, description, date, location, seats, status, organizer_id)
        VALUES (?,?,?,?,?,?,?)
    """, (title, description, date, location, seats, "pending", session["user_id"]))

    conn.commit()
    conn.close()

    return redirect("/organizer/events")


@app.route("/organizer/delete_event/<int:event_id>")
def delete_event(event_id):
    if session.get("role") != "organizer":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DELETE FROM events WHERE id=?", (event_id,))
    conn.commit()
    conn.close()

    flash("Event deleted successfully!", "success")
    return redirect("/organizer/events")



@app.route("/organizer/events")
def organizer_events():
    if session.get("role") != "organizer":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM events WHERE organizer_id=?", (session["user_id"],))
    events = cur.fetchall()
    conn.close()

    return render_template("organizer_events.html", events=events)



@app.route('/event/<int:eid>', methods=['GET','POST'])
def event_detail(eid):
    if request.method == 'POST':
        # booking logic
        user_id = session['user_id']
        ticket_id = f"TKT{eid}{user_id}"
        db.create_booking(user_id, eid, ticket_id)
        return f"Booking Success! Ticket ID: {ticket_id}"

    event = db.get_event_by_id(eid)
    return render_template('event_detail.html', event=event)

@app.route('/mybookings')
def mybookings():
    if session.get("role") != "user":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        SELECT bookings.id, bookings.ticket_id, events.title, events.date
        FROM bookings
        JOIN events ON bookings.event_id = events.id
        WHERE bookings.user_id=?
        ORDER BY bookings.id DESC
    """, (session['user_id'],))

    bookings = cur.fetchall()
    conn.close()

    return render_template("my_bookings.html", bookings=bookings)



@app.route("/organizer/bookings")
def organizer_bookings():
    if session.get("role") != "organizer":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        SELECT bookings.ticket_id, users.name, users.email, events.title, events.date
        FROM bookings
        JOIN users ON bookings.user_id = users.id
        JOIN events ON bookings.event_id = events.id
        ORDER BY bookings.id DESC
    """)

    rows = cur.fetchall()
    conn.close()

    return render_template("organizer_bookings.html", rows=rows)




@app.route("/book/<int:event_id>")
def book(event_id):
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    # get event
    cur.execute("SELECT title, date FROM events WHERE id=?", (event_id,))
    event = cur.fetchone()

    # get user email + name
    cur.execute("SELECT name, email FROM users WHERE id=?", (user_id,))
    user = cur.fetchone()

    # generate ticket id
    ticket_id = "T" + str(int(time.time()))

    # insert booking
    cur.execute("INSERT INTO bookings (user_id,event_id,ticket_id) VALUES (?,?,?)",
                (user_id, event_id, ticket_id))
    conn.commit()
    conn.close()

    # create pdf & send email
    # create pdf & send email
    pdf_path = ticket_pdf(ticket_id, user[0], event[0], event[1])

    send_ticket_email(
        user[1],                      # email
        f"Your Ticket - {event[0]}",  # subject
        "Thank you for booking. Ticket attached.",  # body of mail
        pdf_path                      # pdf file path
    )


    return "<h2>Booking confirmed and ticket mailed ✅</h2><br><a href='/mybookings'>Go to My Bookings</a>"


@app.route("/ticket_pdf/<ticket_id>")
def ticket_pdf(ticket_id):
    filename = f"ticket_{ticket_id}.pdf"
    path = os.path.join("static", filename)

    if not os.path.exists(path):
        # generate automatically if not created
        generate_pdf(ticket_id)

    return send_file(path, as_attachment=True)



@app.route("/cancel_booking/<int:bid>")
def cancel_booking(bid):
    if session.get("role") != "user":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    # TEMP DEBUG ↓↓↓
    cur.execute("SELECT * FROM bookings")
    print("----- ALL BOOKINGS -----")
    print(cur.fetchall())
    print("------------------------")

    # get booking details
    cur.execute("SELECT event_id FROM bookings WHERE id=?", (bid,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return "Invalid booking"

    event_id = row[0]

    # get event title
    cur.execute("SELECT title FROM events WHERE id=?", (event_id,))
    erow = cur.fetchone()
    event_title = erow[0]

    # get user email
    cur.execute("SELECT email FROM users WHERE id=?", (session["user_id"],))
    urow = cur.fetchone()
    user_email = urow[0]

    # delete booking
    cur.execute("DELETE FROM bookings WHERE id=?", (bid,))

    # increment seat count
    cur.execute("UPDATE events SET seats = seats + 1 WHERE id=?", (event_id,))

    conn.commit()
    conn.close()

    # send cancel mail
    send_ticket_email(
        user_email,
        f"Booking Cancelled for {event_title}",
        f"Your booking for '{event_title}' has been cancelled.\nSeat is released."
    )

    return redirect("/my_bookings")

@app.route("/organizer/dashboard")
def organizer_dashboard():
    if session.get("role") != "organizer":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    cur.execute("""
        SELECT e.id, e.title,
               COUNT(b.id) as booked,
               e.seats as available
        FROM events e
        LEFT JOIN bookings b ON e.id = b.event_id
        WHERE e.organizer_id=?
        GROUP BY e.id
    """, (session["user_id"],))

    result = cur.fetchall()
    conn.close()

    return render_template("organizer_dashboard.html", stats=result)

conn = sqlite3.connect(DB_NAME)
cur = conn.cursor()

cur.execute("PRAGMA table_info(events)")
print("events:", cur.fetchall())

cur.execute("PRAGMA table_info(bookings)")
print("bookings:", cur.fetchall())

cur.execute("PRAGMA table_info(users)")
print("users:", cur.fetchall())

conn.close()

@app.route("/close_event/<int:event_id>")
def close_event(event_id):
    if session.get("role") != "organizer":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()

    # check this event belongs to this organizer
    cur.execute("SELECT organizer_id FROM events WHERE id=?", (event_id,))
    row = cur.fetchone()

    if not row:
        conn.close()
        return "Invalid Event"

    if row[0] != session["user_id"]:
        conn.close()
        return "You cannot close others event"

    # close booking
    cur.execute("UPDATE events SET status='closed' WHERE id=?", (event_id,))
    conn.commit()
    conn.close()

    return redirect(f"/event/{event_id}")



@app.route("/user/events")
def user_events():
    if session.get("role") != "user":
        return redirect("/login")

    events = db.get_all_approved_events()
    return render_template("user_events.html", events=events)

@app.route("/user/bookings")
def user_bookings():
    # Check if user is logged in
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]  # use session instead of current_user

    # Call the function from db.py
    bookings = db.get_user_bookings(user_id)

    return render_template("my_bookings.html", bookings=bookings)

@app.route("/book/<int:event_id>", methods=["GET"])
def show_book_page(event_id):
    if session.get("role") != "user":
        return redirect("/login")

    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT id,title,seats FROM events WHERE id=?", (event_id,))
    event = cur.fetchone()
    conn.close()

    return render_template("select_seats.html", event=event)


if __name__ == "__main__":
    create_db()
    app.run(debug=True)
