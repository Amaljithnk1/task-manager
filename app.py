from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit
from werkzeug.security import generate_password_hash, check_password_hash
import psycopg2
import psycopg2.extras
from datetime import datetime
from analytics import get_analytics
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'taskflow-secret-key-2024')
socketio = SocketIO(app, cors_allowed_origins="*")

# ── Database connection ────────────────────────────────────────────────────────
def get_db():
    return psycopg2.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        database=os.environ.get('DB_NAME', 'taskflow'),
        user=os.environ.get('DB_USER', 'postgres'),
        password=os.environ.get('DB_PASSWORD', 'postgres'),
        port=os.environ.get('DB_PORT', 5432)
    )

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

# ── Auth routes ────────────────────────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username', '').strip()
        email    = data.get('email', '').strip()
        password = data.get('password', '')

        if not username or not email or not password:
            return jsonify({'error': 'All fields are required'}), 400

        pw_hash = generate_password_hash(password)
        try:
            conn = get_db()
            cur  = conn.cursor()
            cur.execute(
                'INSERT INTO users (username, email, password_hash) VALUES (%s, %s, %s) RETURNING id',
                (username, email, pw_hash)
            )
            user_id = cur.fetchone()[0]
            conn.commit()
            cur.close(); conn.close()
            session['user_id']  = user_id
            session['username'] = username
            return jsonify({'success': True, 'redirect': url_for('dashboard')})
        except psycopg2.errors.UniqueViolation:
            return jsonify({'error': 'Username or email already exists'}), 409
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data     = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')

        try:
            conn = get_db()
            cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute('SELECT * FROM users WHERE username = %s', (username,))
            user = cur.fetchone()
            cur.close(); conn.close()

            if user and check_password_hash(user['password_hash'], password):
                session['user_id']  = user['id']
                session['username'] = user['username']
                return jsonify({'success': True, 'redirect': url_for('dashboard')})
            return jsonify({'error': 'Invalid username or password'}), 401
        except Exception as e:
            return jsonify({'error': str(e)}), 500

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# ── Dashboard ──────────────────────────────────────────────────────────────────
@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html', username=session['username'])

@app.route('/analytics-page')
@login_required
def analytics_page():
    return render_template('analytics.html', username=session['username'])

# ── REST API: Tasks ────────────────────────────────────────────────────────────
@app.route('/api/tasks', methods=['GET'])
@login_required
def get_tasks():
    status   = request.args.get('status')
    priority = request.args.get('priority')

    query  = 'SELECT * FROM tasks WHERE user_id = %s'
    params = [session['user_id']]

    if status:
        query += ' AND status = %s'; params.append(status)
    if priority:
        query += ' AND priority = %s'; params.append(priority)

    query += ' ORDER BY created_at DESC'

    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(query, params)
        tasks = [dict(t) for t in cur.fetchall()]
        for t in tasks:
            if t.get('created_at'):
                t['created_at'] = t['created_at'].strftime('%Y-%m-%d %H:%M')
        cur.close(); conn.close()
        return jsonify({'tasks': tasks})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks', methods=['POST'])
@login_required
def add_task():
    data        = request.get_json()
    title       = data.get('title', '').strip()
    description = data.get('description', '').strip()
    priority    = data.get('priority', 'medium')
    status      = data.get('status', 'pending')

    if not title:
        return jsonify({'error': 'Title is required'}), 400

    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            '''INSERT INTO tasks (user_id, title, description, priority, status)
               VALUES (%s, %s, %s, %s, %s) RETURNING *''',
            (session['user_id'], title, description, priority, status)
        )
        task = dict(cur.fetchone())
        task['created_at'] = task['created_at'].strftime('%Y-%m-%d %H:%M')
        conn.commit(); cur.close(); conn.close()

        # Emit WebSocket event to all connected clients
        socketio.emit('task_added', {
            'task': task,
            'message': f'New task "{title}" was added!',
            'user': session['username']
        })
        return jsonify({'task': task}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks/<int:task_id>', methods=['PUT'])
@login_required
def update_task(task_id):
    data        = request.get_json()
    title       = data.get('title', '').strip()
    description = data.get('description', '').strip()
    priority    = data.get('priority')
    status      = data.get('status')

    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            '''UPDATE tasks SET title=%s, description=%s, priority=%s, status=%s
               WHERE id=%s AND user_id=%s RETURNING *''',
            (title, description, priority, status, task_id, session['user_id'])
        )
        task = cur.fetchone()
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        task = dict(task)
        task['created_at'] = task['created_at'].strftime('%Y-%m-%d %H:%M')
        conn.commit(); cur.close(); conn.close()

        socketio.emit('task_updated', {
            'task': task,
            'message': f'Task "{title}" was updated!',
            'user': session['username']
        })
        return jsonify({'task': task})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    try:
        conn = get_db()
        cur  = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(
            'DELETE FROM tasks WHERE id=%s AND user_id=%s RETURNING title',
            (task_id, session['user_id'])
        )
        task = cur.fetchone()
        if not task:
            return jsonify({'error': 'Task not found'}), 404

        conn.commit(); cur.close(); conn.close()

        socketio.emit('task_deleted', {
            'task_id': task_id,
            'message': f'Task "{task["title"]}" was deleted!',
            'user': session['username']
        })
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ── REST API: Analytics ────────────────────────────────────────────────────────
@app.route('/api/analytics')
@login_required
def analytics():
    try:
        data = get_analytics(session['user_id'])
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ── WebSocket events ───────────────────────────────────────────────────────────
@socketio.on('connect')
def on_connect():
    emit('connected', {'message': 'WebSocket connected — live updates active'})

@socketio.on('disconnect')
def on_disconnect():
    pass

# ── Run ────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)
