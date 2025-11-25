# models.py
from db import get_db
from werkzeug.security import generate_password_hash, check_password_hash

# USERS
def create_user(name, email, password, avatar=None, bio=None):
    db = get_db()
    hashed = generate_password_hash(password)
    cur = db.execute(
        'INSERT INTO users (name, email, password, avatar, bio) VALUES (?, ?, ?, ?, ?)',
        (name, email, hashed, avatar, bio)
    )
    db.commit()
    return cur.lastrowid

def find_user_by_email(email):
    db = get_db()
    return db.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()

def find_user_by_id(user_id):
    db = get_db()
    return db.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()

def verify_user(email, password):
    user = find_user_by_email(email)
    if not user:
        return None
    if check_password_hash(user['password'], password):
        return user
    return None

def update_profile(user_id, name, bio, avatar):
    db = get_db()
    db.execute('UPDATE users SET name = ?, bio = ?, avatar = ? WHERE id = ?', (name, bio, avatar, user_id))
    db.commit()

# SCHOOLS
def add_school(name, address, contact):
    db = get_db()
    cur = db.execute('INSERT INTO schools (name, address, contact) VALUES (?, ?, ?)', (name, address, contact))
    db.commit()
    return cur.lastrowid

def list_schools():
    db = get_db()
    return db.execute('SELECT * FROM schools ORDER BY name').fetchall()

def get_school(school_id):
    db = get_db()
    return db.execute('SELECT * FROM schools WHERE id = ?', (school_id,)).fetchone()

# MATERIALS
def add_material(title, description, condition, quantity, location, school_id, owner_id):
    db = get_db()
    cur = db.execute(
        'INSERT INTO materials (title, description, condition, quantity, location, school_id, owner_id) VALUES (?, ?, ?, ?, ?, ?, ?)',
        (title, description, condition, quantity, location, school_id, owner_id)
    )
    db.commit()
    return cur.lastrowid

def list_materials():
    db = get_db()
    return db.execute(
        'SELECT m.*, u.name as owner_name, s.name as school_name FROM materials m '
        'LEFT JOIN users u ON m.owner_id = u.id '
        'LEFT JOIN schools s ON m.school_id = s.id '
        'ORDER BY m.created_at DESC'
    ).fetchall()

def get_material(material_id):
    db = get_db()
    return db.execute('SELECT * FROM materials WHERE id = ?', (material_id,)).fetchone()

# FRIENDSHIPS
def send_friend_request(requester_id, requested_id):
    db = get_db()
    # check existing
    existing = db.execute(
        'SELECT * FROM friendships WHERE (requester_id = ? AND requested_id = ?) OR (requester_id = ? AND requested_id = ?)',
        (requester_id, requested_id, requested_id, requester_id)
    ).fetchone()
    if existing:
        return None
    cur = db.execute('INSERT INTO friendships (requester_id, requested_id) VALUES (?, ?)', (requester_id, requested_id))
    db.commit()
    return cur.lastrowid

def list_friend_requests(user_id):
    db = get_db()
    return db.execute('SELECT f.*, u.name as requester_name FROM friendships f JOIN users u ON f.requester_id = u.id WHERE f.requested_id = ? AND f.status = "pending"', (user_id,)).fetchall()

def respond_friend_request(fid, status):
    db = get_db()
    db.execute('UPDATE friendships SET status = ? WHERE id = ?', (status, fid))
    db.commit()

def list_friends(user_id):
    db = get_db()
    return db.execute(
        'SELECT u.* FROM users u JOIN friendships f ON ( (f.requester_id = ? AND f.requested_id = u.id) OR (f.requested_id = ? AND f.requester_id = u.id) ) '
        'WHERE f.status = "accepted"',
        (user_id, user_id)
    ).fetchall()

# MESSAGES
def add_message(sender_id, receiver_id, content):
    db = get_db()
    cur = db.execute('INSERT INTO messages (sender_id, receiver_id, content) VALUES (?, ?, ?)', (sender_id, receiver_id, content))
    db.commit()
    return cur.lastrowid

def get_conversation(user_a, user_b, limit=200):
    db = get_db()
    return db.execute(
        'SELECT m.*, s.name as sender_name FROM messages m JOIN users s ON m.sender_id = s.id '
        'WHERE (sender_id = ? AND receiver_id = ?) OR (sender_id = ? AND receiver_id = ?) '
        'ORDER BY m.timestamp',
        (user_a, user_b, user_b, user_a)
    ).fetchall()

# HISTORY
def add_history(material_id, user_id, action, notes=None):
    db = get_db()
    db.execute('INSERT INTO history (material_id, user_id, action, notes) VALUES (?, ?, ?, ?)', (material_id, user_id, action, notes))
    db.commit()

def list_history():
    db = get_db()
    return db.execute(
        'SELECT h.*, m.title as material_title, u.name as user_name '
        'FROM history h LEFT JOIN materials m ON h.material_id = m.id LEFT JOIN users u ON h.user_id = u.id '
        'ORDER BY h.timestamp DESC'
    ).fetchall()
