import sqlite3
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'my_secret_key_task_manager'
DATABASE = os.path.join(os.path.dirname(__file__), 'tasks.db')


# ==================== اتصال به دیتابیس ====================

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    conn = sqlite3.connect(DATABASE)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT NOT NULL,
            description TEXT DEFAULT '',
            priority    TEXT DEFAULT 'medium',
            status      TEXT DEFAULT 'pending',
            created_at  TEXT DEFAULT (datetime('now','localtime')),
            user_id     INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')
    conn.commit()
    conn.close()


# ==================== Decorator احراز هویت ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('برای دسترسی ابتدا وارد شوید.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# ==================== تابع کمکی فرمت تاریخ ====================
# چون SQLite تاریخ رو string ذخیره می‌کنه، اینجا برشش می‌زنیم
# و دیگه توی template از strftime استفاده نمی‌کنیم

def format_date(date_str):
    if date_str and len(date_str) >= 10:
        return date_str[:10]
    return date_str or ''


# ==================== Controllers (لایه Controller) ====================

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')

        if not username or not password:
            flash('لطفاً همه فیلدها را پر کنید.', 'danger')
            return render_template('register.html')

        if password != confirm:
            flash('رمز عبور و تکرار آن یکسان نیستند.', 'danger')
            return render_template('register.html')

        db = get_db()
        existing = db.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        if existing:
            flash('این نام کاربری قبلاً استفاده شده.', 'danger')
            return render_template('register.html')

        hashed = generate_password_hash(password)
        db.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed))
        db.commit()
        flash('ثبت‌نام موفق! الان وارد شوید.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        db   = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()

        if user and check_password_hash(user['password'], password):
            session['user_id']  = user['id']
            session['username'] = user['username']
            flash(f'خوش آمدید، {user["username"]}!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('نام کاربری یا رمز اشتباه است.', 'danger')

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('با موفقیت خارج شدید.', 'info')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    db      = get_db()
    user_id = session['user_id']
    status_filter   = request.args.get('status', 'all')
    priority_filter = request.args.get('priority', 'all')

    query  = 'SELECT * FROM tasks WHERE user_id = ?'
    params = [user_id]

    if status_filter != 'all':
        query  += ' AND status = ?'
        params.append(status_filter)
    if priority_filter != 'all':
        query  += ' AND priority = ?'
        params.append(priority_filter)

    query += ' ORDER BY id DESC'

    raw_tasks = db.execute(query, params).fetchall()

    # تبدیل به dict و اضافه کردن تاریخ فرمت‌شده
    tasks = []
    for row in raw_tasks:
        t = dict(row)
        t['date_display'] = format_date(t['created_at'])
        tasks.append(t)

    total   = db.execute('SELECT COUNT(*) FROM tasks WHERE user_id = ?', (user_id,)).fetchone()[0]
    done    = db.execute('SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status = "done"',    (user_id,)).fetchone()[0]
    pending = db.execute('SELECT COUNT(*) FROM tasks WHERE user_id = ? AND status = "pending"', (user_id,)).fetchone()[0]

    return render_template('dashboard.html',
                           tasks=tasks,
                           total=total,
                           done=done,
                           pending=pending,
                           status_filter=status_filter,
                           priority_filter=priority_filter)


@app.route('/task/create', methods=['GET', 'POST'])
@login_required
def create_task():
    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '')
        priority    = request.form.get('priority', 'medium')

        if not title:
            flash('عنوان تسک نمی‌تواند خالی باشد.', 'danger')
            return render_template('task_form.html', task=None)

        db = get_db()
        db.execute(
            'INSERT INTO tasks (title, description, priority, user_id) VALUES (?, ?, ?, ?)',
            (title, description, priority, session['user_id'])
        )
        db.commit()
        flash('تسک با موفقیت اضافه شد.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('task_form.html', task=None)


@app.route('/task/edit/<int:task_id>', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    db   = get_db()
    row  = db.execute(
        'SELECT * FROM tasks WHERE id = ? AND user_id = ?',
        (task_id, session['user_id'])
    ).fetchone()

    if not row:
        flash('تسک پیدا نشد.', 'danger')
        return redirect(url_for('dashboard'))

    task = dict(row)

    if request.method == 'POST':
        title       = request.form.get('title', '').strip()
        description = request.form.get('description', '')
        priority    = request.form.get('priority', 'medium')
        status      = request.form.get('status', 'pending')

        if not title:
            flash('عنوان تسک نمی‌تواند خالی باشد.', 'danger')
            return render_template('task_form.html', task=task)

        db.execute(
            'UPDATE tasks SET title=?, description=?, priority=?, status=? WHERE id=?',
            (title, description, priority, status, task_id)
        )
        db.commit()
        flash('تسک ویرایش شد.', 'success')
        return redirect(url_for('dashboard'))

    return render_template('task_form.html', task=task)


@app.route('/task/delete/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    db = get_db()
    db.execute('DELETE FROM tasks WHERE id = ? AND user_id = ?', (task_id, session['user_id']))
    db.commit()
    flash('تسک حذف شد.', 'info')
    return redirect(url_for('dashboard'))


@app.route('/task/toggle/<int:task_id>', methods=['POST'])
@login_required
def toggle_task(task_id):
    db  = get_db()
    row = db.execute(
        'SELECT status FROM tasks WHERE id = ? AND user_id = ?',
        (task_id, session['user_id'])
    ).fetchone()

    if row:
        new_status = 'done' if row['status'] == 'pending' else 'pending'
        db.execute('UPDATE tasks SET status = ? WHERE id = ?', (new_status, task_id))
        db.commit()

    return redirect(url_for('dashboard'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
