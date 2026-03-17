import json
from flask import Flask, request, redirect, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector
import os

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'

def get_db():
    return mysql.connector.connect(
        host="localhost", user="root",
        password="mysql2026", database="todo_db"
    )

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(100) NOT NULL UNIQUE,
        password VARCHAR(255) NOT NULL)''')
    c.execute('''CREATE TABLE IF NOT EXISTS tasks (
        id INT AUTO_INCREMENT PRIMARY KEY,
        title VARCHAR(255) NOT NULL,
        done BOOLEAN DEFAULT 0,
        user_id INT,
        notes TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id))''')
    try:
        c.execute('ALTER TABLE tasks ADD COLUMN notes TEXT')
    except:
        pass
    conn.commit()
    conn.close()

def load_template(name):
    path = os.path.join(os.path.dirname(__file__), 'templates', name)
    with open(path, 'r') as f:
        return f.read()

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect('/login')

    search = request.args.get('search', '')
    filt   = request.args.get('filter', 'all')
    uid    = session['user_id']
    conn   = get_db()
    c      = conn.cursor()

    if search and filt == 'done':
        c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s AND title LIKE %s AND done=1', (uid, '%'+search+'%'))
    elif search and filt == 'pending':
        c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s AND title LIKE %s AND done=0', (uid, '%'+search+'%'))
    elif search:
        c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s AND title LIKE %s', (uid, '%'+search+'%'))
    elif filt == 'done':
        c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s AND done=1', (uid,))
    elif filt == 'pending':
        c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s AND done=0', (uid,))
    else:
        c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s', (uid,))

    rows  = c.fetchall()
    conn.close()

    total  = len(rows)
    done_n = sum(1 for t in rows if t[2])
    pend_n = total - done_n
    pct    = str(round((done_n / total * 100) if total > 0 else 0)) + "%"
    tasks  = [{'id': t[0], 'title': t[1], 'done': bool(t[2]), 'notes': t[3] or ''} for t in rows]

    html = load_template('index.html')
    html = html.replace('USERNAME',       session.get('username', ''))
    html = html.replace('TOTAL',          str(total))
    html = html.replace('DONE_COUNT',     str(done_n))
    html = html.replace('PENDING_COUNT',  str(pend_n))
    html = html.replace('PERCENT_VALUE',  pct)
    html = html.replace('SEARCH_VALUE',   search)
    html = html.replace('FILTER_VALUE',   filt)
    html = html.replace('USERNAME_VALUE', session.get('username', ''))
    html = html.replace('TASKS_JSON',     json.dumps(tasks))
    return html

@app.route('/add', methods=['POST'])
def add():
    if 'user_id' not in session:
        return redirect('/login')
    title = request.form.get('title', '')
    notes = request.form.get('notes', '')
    if title:
        conn = get_db()
        c = conn.cursor()
        c.execute('INSERT INTO tasks (title,notes,user_id) VALUES (%s,%s,%s)', (title, notes, session['user_id']))
        conn.commit()
        conn.close()
    return redirect('/')

@app.route('/delete/<int:tid>')
def delete(tid):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    c = conn.cursor()
    c.execute('DELETE FROM tasks WHERE id=%s AND user_id=%s', (tid, session['user_id']))
    conn.commit()
    conn.close()
    return redirect('/')

@app.route('/complete/<int:tid>')
def complete(tid):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT done FROM tasks WHERE id=%s AND user_id=%s', (tid, session['user_id']))
    row = c.fetchone()
    if row:
        c.execute('UPDATE tasks SET done=%s WHERE id=%s', (0 if row[0] else 1, tid))
        conn.commit()
    conn.close()
    return redirect('/')

@app.route('/edit/<int:tid>')
def edit(tid):
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id,title,notes FROM tasks WHERE id=%s AND user_id=%s', (tid, session['user_id']))
    row = c.fetchone()
    conn.close()
    html = load_template('edit.html')
    html = html.replace('TASK_TITLE', row[1])
    html = html.replace('TASK_NOTES', row[2] or '')
    html = html.replace('TASK_ID',    str(row[0]))
    return html

@app.route('/update/<int:tid>', methods=['POST'])
def update(tid):
    if 'user_id' not in session:
        return redirect('/login')
    title = request.form.get('title', '')
    notes = request.form.get('notes', '')
    if title:
        conn = get_db()
        c = conn.cursor()
        c.execute('UPDATE tasks SET title=%s,notes=%s WHERE id=%s AND user_id=%s', (title, notes, tid, session['user_id']))
        conn.commit()
        conn.close()
    return redirect('/')

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT COUNT(*) FROM tasks WHERE user_id=%s', (session['user_id'],))
    total = c.fetchone()[0]
    c.execute('SELECT COUNT(*) FROM tasks WHERE user_id=%s AND done=1', (session['user_id'],))
    done  = c.fetchone()[0]
    pend  = total - done
    pct   = str(round((done / total * 100) if total > 0 else 0)) + "%"
    c.execute('SELECT id,title,done,notes FROM tasks WHERE user_id=%s', (session['user_id'],))
    rows  = c.fetchall()
    conn.close()
    tasks = [{'id': t[0], 'title': t[1], 'done': bool(t[2]), 'notes': t[3] or ''} for t in rows]

    html = load_template('dashboard.html')
    html = html.replace('USERNAME_VAL', session.get('username', ''))
    html = html.replace('TOTAL_VAL',    str(total))
    html = html.replace('DONE_VAL',     str(done))
    html = html.replace('PENDING_VAL',  str(pend))
    html = html.replace('PERCENT_VAL',  pct)
    html = html.replace('TASKS_JSON',   json.dumps(tasks))
    return html

@app.route('/login', methods=['GET', 'POST'])
def login():
    error = ''
    if request.method == 'POST':
        uname = request.form.get('username', '')
        pwd   = request.form.get('password', '')
        conn  = get_db()
        c     = conn.cursor()
        c.execute('SELECT * FROM users WHERE username=%s', (uname,))
        user  = c.fetchone()
        conn.close()
        if user and check_password_hash(user[2], pwd):
            session['user_id']  = user[0]
            session['username'] = user[1]
            return redirect('/')
        error = 'Invalid username or password!'
    html = load_template('login.html')
    html = html.replace('ERROR_MSG', error)
    return html

@app.route('/register', methods=['GET', 'POST'])
def register():
    error = ''
    if request.method == 'POST':
        uname = request.form.get('username', '')
        pwd   = request.form.get('password', '')
        try:
            conn = get_db()
            c = conn.cursor()
            c.execute('INSERT INTO users (username,password) VALUES (%s,%s)', (uname, generate_password_hash(pwd)))
            conn.commit()
            conn.close()
            return redirect('/login')
        except:
            error = 'Username already exists!'
    html = load_template('register.html')
    html = html.replace('ERROR_MSG', error)
    return html

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/static/<path:filename>')
def static_files(filename):
    return send_from_directory('static', filename)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)