import sqlite3

DB_NAME = "database.db"


conn = sqlite3.connect("database.db", check_same_thread=False)
cur = conn.cursor()

# Create Users table if not exists
cur.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT,
    role TEXT
)
""")

# Create Events table if not exists
cur.execute("""
CREATE TABLE IF NOT EXISTS events(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    description TEXT,
    date TEXT,
    location TEXT,
    seats INTEGER,
    organizer_id INTEGER
)
""")

# Create Bookings table if not exists
cur.execute("""
CREATE TABLE IF NOT EXISTS bookings(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    event_id INTEGER,
    ticket_id TEXT
)
""")

conn.commit()


# functions
def create_user(name, email, password, role):
    cur.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                (name, email, password, role))
    conn.commit()

def get_user_by_email(email):
    cur.execute("SELECT * FROM users WHERE email=?", (email,))
    return cur.fetchone()

def create_event(title, description, date, location, seats, organizer_id):
    cur.execute("""
        INSERT INTO events(title, description, date, location, seats, organizer_id)
        VALUES(?,?,?,?,?,?)
    """, (title, description, date, location, seats, organizer_id))
    conn.commit()

def get_all_events():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM events")
    rows = cur.fetchall()
    conn.close()
    return rows


def get_event_by_id(event_id):
    cur = conn.cursor()
    cur.execute("SELECT * FROM events WHERE id=?", (event_id,))
    return cur.fetchone()

def create_booking(user_id, event_id, ticket_id):
    cur = conn.cursor()
    cur.execute("INSERT INTO bookings(user_id,event_id,ticket_id) VALUES(?,?,?)",
                (user_id, event_id, ticket_id))
    conn.commit()

def get_user_bookings(uid):
    cur = conn.cursor()
    cur.execute("""
        SELECT b.id, b.ticket_id, e.title, e.date
        FROM bookings b
        JOIN events e ON b.event_id = e.id
        WHERE b.user_id=?
    """, (uid,))
    return cur.fetchall()


def get_all_bookings_for_organizer(organizer_id):
    cur = conn.cursor()
    cur.execute("""
        SELECT bookings.id as booking_id,
               bookings.event_id,
               bookings.user_id,
               events.title,
               users.email
        FROM bookings
        JOIN events ON bookings.event_id = events.id
        JOIN users ON bookings.user_id = users.id
        WHERE events.organizer_id=?
    """,(organizer_id,))
    return cur.fetchall()


def check_already_booked(user_id, event_id):
    cur = conn.cursor()
    cur.execute("SELECT id FROM bookings WHERE user_id=? AND event_id=?", (user_id, event_id))
    row = cur.fetchone()
    if row:
        return True
    return False

def book_event(user_id, event_id):
    cur = conn.cursor()
    ticket_id = f"TKT{event_id}{user_id}"
    cur.execute("INSERT INTO bookings (user_id, event_id, ticket_id) VALUES (?,?,?)",
                (user_id, event_id, ticket_id))
    conn.commit()

def get_all_approved_events():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT * FROM events WHERE status='Approved'")
    data = cur.fetchall()
    conn.close()
    return data


def get_user_by_id(uid):
    cur = conn.cursor()
    cur.execute("SELECT id, name, email FROM users WHERE id=?", (uid,))
    return cur.fetchone()

def get_organizer_bookings(org_id):
    cur = conn.cursor()
    cur.execute("""
        SELECT b.id, e.title, u.name, b.ticket_id
        FROM bookings b
        JOIN events e ON b.event_id = e.id
        JOIN users u ON b.user_id = u.id
        WHERE e.organizer_id=?
    """, (org_id,))
    return cur.fetchall()

