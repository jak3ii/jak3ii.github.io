from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
import sqlite3
from datetime import datetime
from uuid import uuid4

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret")

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:////tmp/blog.db")


def db_path():
    value = DATABASE_URL.strip()
    if value.startswith("postgres://") or value.startswith("postgresql://"):
        return "/tmp/blog.db"
    if value.startswith("sqlite:///"):
        path = value.replace("sqlite:///", "", 1)
    else:
        path = value
    if not path.startswith("/tmp/"):
        path = "/tmp/blog.db"
    return path


def get_conn():
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS posts (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS contacts (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        columns = [r[1] for r in conn.execute("PRAGMA table_info(contacts)").fetchall()]
        if "is_read" not in columns:
            conn.execute("ALTER TABLE contacts ADD COLUMN is_read INTEGER NOT NULL DEFAULT 0")


def load_posts():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, title, content, created_at FROM posts ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def create_post_record(title, content):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO posts (id, title, content, created_at) VALUES (?, ?, ?, ?)",
            (str(uuid4()), title, content, datetime.utcnow().isoformat()),
        )


def delete_post_record(post_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM posts WHERE id = ?", (post_id,))


def load_contacts():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, name, email, message, created_at, is_read FROM contacts ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def get_contact(contact_id):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, name, email, message, created_at, is_read FROM contacts WHERE id = ?",
            (contact_id,),
        ).fetchone()
        return dict(row) if row else None


def create_contact_record(name, email, message):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO contacts (id, name, email, message, created_at, is_read) VALUES (?, ?, ?, ?, ?, 0)",
            (str(uuid4()), name, email, message, datetime.utcnow().isoformat()),
        )


def mark_contact_read(contact_id):
    with get_conn() as conn:
        conn.execute("UPDATE contacts SET is_read = 1 WHERE id = ?", (contact_id,))


def delete_contact_record(contact_id):
    with get_conn() as conn:
        conn.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))


def is_admin():
    return session.get("is_admin", False)


@app.route('/')
def home():
    return render_template('index.html')


@app.route('/projects')
def projects():
    return render_template('projects.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/skills')
def skills():
    return render_template('skills.html')


@app.route('/blog')
def blog():
    return render_template('blog.html', posts=load_posts())


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        message = request.form.get('message', '').strip()

        if not name or not email or not message:
            flash('Please complete all fields before sending.', 'error')
            return render_template('contact.html')

        create_contact_record(name, email, message)
        flash('Message sent successfully ☕', 'success')
        return redirect(url_for('contact'))

    return render_template('contact.html')


@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password', '')
        expected_password = os.environ.get('ADMIN_PASSWORD', 'admin123')
        if password == expected_password:
            session['is_admin'] = True
            return redirect(url_for('admin_dashboard'))
        flash('Invalid password. Try again.', 'error')
    return render_template('admin_login.html')


@app.route('/admin/dashboard')
def admin_dashboard():
    if not is_admin():
        return redirect(url_for('admin_login'))
    return render_template('admin_dashboard.html', posts=load_posts(), contacts=load_contacts())


@app.route('/admin/contacts/<contact_id>')
def admin_contact_detail(contact_id):
    if not is_admin():
        return redirect(url_for('admin_login'))
    contact = get_contact(contact_id)
    if not contact:
        flash('Contact message not found.', 'error')
        return redirect(url_for('admin_dashboard'))
    return render_template('admin_contact_detail.html', contact=contact)


@app.route('/admin/contacts/<contact_id>/read', methods=['POST'])
def admin_mark_contact_read(contact_id):
    if not is_admin():
        return redirect(url_for('admin_login'))
    mark_contact_read(contact_id)
    flash('Message marked as read.', 'success')
    return redirect(url_for('admin_contact_detail', contact_id=contact_id))


@app.route('/admin/contacts/<contact_id>/delete', methods=['POST'])
def admin_delete_contact(contact_id):
    if not is_admin():
        return redirect(url_for('admin_login'))
    delete_contact_record(contact_id)
    flash('Contact message deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/posts', methods=['POST'])
def create_post():
    if not is_admin():
        return redirect(url_for('admin_login'))

    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    if not title or not content:
        flash('Title and content are required.', 'error')
        return redirect(url_for('admin_dashboard'))

    create_post_record(title, content)
    flash('Post created.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/posts/<post_id>/delete', methods=['POST'])
def delete_post(post_id):
    if not is_admin():
        return redirect(url_for('admin_login'))

    delete_post_record(post_id)
    flash('Post deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/logout', methods=['POST'])
def admin_logout():
    session.pop('is_admin', None)
    flash('Logged out.', 'success')
    return redirect(url_for('admin_login'))


init_db()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
