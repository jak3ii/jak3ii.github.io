from flask import Flask, render_template, request, redirect, url_for, session, flash
import os
import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-this-secret")

DATA_DIR = Path("data")
POSTS_FILE = DATA_DIR / "posts.json"


def load_posts():
    if not POSTS_FILE.exists():
        return []
    with POSTS_FILE.open("r", encoding="utf-8") as f:
        posts = json.load(f)
    return sorted(posts, key=lambda p: p.get("created_at", ""), reverse=True)


def save_posts(posts):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with POSTS_FILE.open("w", encoding="utf-8") as f:
        json.dump(posts, f, indent=2, ensure_ascii=False)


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


@app.route('/contact')
def contact():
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
    return render_template('admin_dashboard.html', posts=load_posts())


@app.route('/admin/posts', methods=['POST'])
def create_post():
    if not is_admin():
        return redirect(url_for('admin_login'))

    title = request.form.get('title', '').strip()
    content = request.form.get('content', '').strip()
    if not title or not content:
        flash('Title and content are required.', 'error')
        return redirect(url_for('admin_dashboard'))

    posts = load_posts()
    posts.append({
        'id': str(uuid4()),
        'title': title,
        'content': content,
        'created_at': datetime.utcnow().isoformat()
    })
    save_posts(posts)
    flash('Post created.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/posts/<post_id>/delete', methods=['POST'])
def delete_post(post_id):
    if not is_admin():
        return redirect(url_for('admin_login'))

    posts = load_posts()
    updated_posts = [post for post in posts if post.get('id') != post_id]
    save_posts(updated_posts)
    flash('Post deleted.', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/logout', methods=['POST'])
def admin_logout():
    session.pop('is_admin', None)
    flash('Logged out.', 'success')
    return redirect(url_for('admin_login'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 8080)))
