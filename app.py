# app.py
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from db import init_db, close_connection
import models
import os
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.teardown_appcontext(close_connection)

# SocketIO
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='eventlet')

# Init DB
if not os.path.exists('database.db'):
    init_db(app)

# ---------- Helpers ----------
def current_user():
    return session.get('user')

# ---------- Routes ----------
@app.route('/')
def index():
    materials = models.list_materials()
    return render_template('index.html', materials=materials, user=current_user())

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name').strip()
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')
        if not name or not email or not password:
            flash('Preencha todos os campos.', 'danger')
            return redirect(url_for('register'))
        if models.find_user_by_email(email):
            flash('E-mail já cadastrado.', 'danger')
            return redirect(url_for('register'))
        uid = models.create_user(name, email, password)
        flash('Cadastro realizado. Faça login.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')
        user = models.verify_user(email, password)
        if user:
            session['user'] = {'id': user['id'], 'name': user['name'], 'email': user['email']}
            flash('Login realizado.', 'success')
            return redirect(url_for('index'))
        flash('Credenciais inválidas.', 'danger')
        return redirect(url_for('login'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    flash('Você saiu.', 'info')
    return redirect(url_for('index'))

# Materials
@app.route('/materials/new', methods=['GET','POST'])
def add_material():
    if not current_user():
        flash('Faça login para cadastrar materiais.', 'warning')
        return redirect(url_for('login'))
    if request.method == 'POST':
        title = request.form.get('title').strip()
        description = request.form.get('description', '').strip()
        condition = request.form.get('condition', '').strip()
        quantity = int(request.form.get('quantity') or 1)
        location = request.form.get('location', '').strip()
        school_id = request.form.get('school_id') or None
        owner_id = current_user()['id']
        mid = models.add_material(title, description, condition, quantity, location, school_id, owner_id)
        models.add_history(mid, owner_id, 'cadastrado', f'Cadastro por {current_user()["name"]}')
        flash('Material cadastrado.', 'success')
        return redirect(url_for('index'))
    schools = models.list_schools()
    return render_template('add_material.html', user=current_user(), schools=schools)

# Schools
@app.route('/schools')
def schools():
    schools = models.list_schools()
    return render_template('schools.html', schools=schools, user=current_user())

@app.route('/schools/new', methods=['GET','POST'])
def add_school():
    if request.method == 'POST':
        name = request.form.get('name').strip()
        address = request.form.get('address','').strip()
        contact = request.form.get('contact','').strip()
        models.add_school(name, address, contact)
        flash('Escola cadastrada.', 'success')
        return redirect(url_for('schools'))
    return render_template('add_school.html', user=current_user())

# Friends
@app.route('/friends')
def friends():
    user = current_user()
    if not user:
        flash('Faça login.', 'warning')
        return redirect(url_for('login'))
    requests = models.list_friend_requests(user['id'])
    friends = models.list_friends(user['id'])
    return render_template('friends.html', requests=requests, friends=friends, user=user)

@app.route('/friends/send/<int:uid>', methods=['POST'])
def send_friend(uid):
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    models.send_friend_request(user['id'], uid)
    flash('Pedido enviado.', 'success')
    return redirect(url_for('friends'))

@app.route('/friends/respond', methods=['POST'])
def respond_friend():
    fid = request.form.get('fid')
    action = request.form.get('action')  # accept or reject
    if action == 'accept':
        models.respond_friend_request(fid, 'accepted')
        flash('Pedido aceito.', 'success')
    else:
        models.respond_friend_request(fid, 'rejected')
        flash('Pedido recusado.', 'info')
    return redirect(url_for('friends'))

# Chat page
@app.route('/chat')
def chat_page():
    user = current_user()
    if not user:
        flash('Faça login para usar o chat.', 'warning')
        return redirect(url_for('login'))
    friends = models.list_friends(user['id'])
    return render_template('chat.html', user=user, friends=friends)

# API to get conversation
@app.route('/api/conversation/<int:other_id>')
def api_conversation(other_id):
    user = current_user()
    if not user:
        return jsonify({'error': 'login required'}), 401
    conv = models.get_conversation(user['id'], other_id)
    messages = [dict(m) for m in conv]
    return jsonify(messages)

# SocketIO events
@socketio.on('join')
def on_join(data):
    room = data.get('room')
    join_room(room)

@socketio.on('leave')
def on_leave(data):
    room = data.get('room')
    leave_room(room)

@socketio.on('send_message')
def handle_send_message(data):
    sender_id = data.get('sender_id')
    receiver_id = data.get('receiver_id')
    content = data.get('content')
    if not sender_id or not receiver_id or not content:
        return
    models.add_message(sender_id, receiver_id, content)
    room = f'room_{min(sender_id, receiver_id)}_{max(sender_id, receiver_id)}'
    emit('receive_message', {
        'sender_id': sender_id,
        'receiver_id': receiver_id,
        'content': content
    }, room=room)

# Search
@app.route('/search')
def search():
    q = request.args.get('q','').strip().lower()
    materials = models.list_materials()
    if q:
        results = [m for m in materials if q in (m['title'] or '').lower() or q in (m['description'] or '').lower() or (m['school_name'] or '').lower().find(q) != -1]
    else:
        results = materials
    return render_template('index.html', materials=results, user=current_user())

if __name__ == "__main__":
    import eventlet
    import eventlet.wsgi
    socketio.run(app, host="0.0.0.0", port=5000)
