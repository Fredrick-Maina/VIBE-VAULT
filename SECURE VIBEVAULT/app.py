import os
import sqlite3
import pickle
import base64
import subprocess
from flask import Flask, request, render_template, render_template_string, redirect, url_for, session, send_file, Response, jsonify
from config import Config
from database import init_db, DB_FILE

app = Flask(__name__)
app.config.from_object(Config)

def get_db():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

# Ensure DB exists
if not os.path.exists(DB_FILE):
    init_db()

@app.context_processor
def inject_user():
    user_id = session.get('user_id')
    if user_id:
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        conn.close()
        return dict(current_user=user)
    return dict(current_user=None)

# ----------------------------------------------------
# 1. HOME & DASHBOARD
# ----------------------------------------------------
@app.route('/')
def index():
    return render_template('index.html')

# ----------------------------------------------------
# 2. AUTHENTICATION (Vulnerability: SQL Injection)
# ----------------------------------------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')

        try:
            conn = get_db()
            
            # FIXED: Use parameterized queries to prevent SQL injection
            
            query = "SELECT * FROM users WHERE username = ?"
            
            #The below lines has verbose output, commented out because in pentesting
            # an error is also information.
            #print(f"[DEBUG SQL Query]: {query}")

            """
            if you want to use cursor.execute with parameters, you can do it like this:
            query = "SELECT * FROM users WHERE username = ?"
            cursor.execute(query, (username,))
            user = cursor.fetchone()
            conn.close()
            """
            
            user = conn.execute(query).fetchone()
            conn.close()

            if user:
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']
                return redirect(url_for('dashboard'))
            else:
                error = "Invalid credentials!"
        except Exception as e:
            # error = f"Database Error: {str(e)}"
            error = "Invalid credentials!"  # Generic error message to avoid information leakage

    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    return render_template('dashboard.html')

# ----------------------------------------------------
# 3. NOTES & SEARCH (Vulnerabilities: SQLi + Stored XSS)
# ----------------------------------------------------
@app.route('/notes', methods=['GET'])
def notes():
    search_query = request.args.get('search', '')
    conn = get_db()

    if search_query:
        # VULNERABLE: Unsanitized SQL search parameter concatenation (SQL Injection)
        query = f"SELECT notes.*, users.username FROM notes JOIN users ON notes.user_id = users.id WHERE (notes.title LIKE '%{search_query}%' OR notes.content LIKE '%{search_query}%')"
        print(f"[DEBUG SQLi Notes Query]: {query}")
        try:
            notes_list = conn.execute(query).fetchall()
        except Exception as e:
            notes_list = []
            print(f"[SQL Error]: {e}")
    else:
        # Normal query showing public notes or user notes
        notes_list = conn.execute("SELECT notes.*, users.username FROM notes JOIN users ON notes.user_id = users.id WHERE is_private = 0 OR user_id = ?", (session.get('user_id', 0),)).fetchall()
    
    conn.close()
    return render_template('notes.html', notes=notes_list, search=search_query)

@app.route('/notes/create', methods=['POST'])
def create_note():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    title = request.form.get('title', '')
    content = request.form.get('content', '') # VULNERABLE: Stored XSS if rendered with safe tag
    is_private = 1 if request.form.get('is_private') else 0
    
    conn = get_db()
    conn.execute("INSERT INTO notes (user_id, title, content, is_private) VALUES (?, ?, ?, ?)",
                 (session['user_id'], title, content, is_private))
    conn.commit()
    conn.close()
    return redirect(url_for('notes'))

# ----------------------------------------------------
# 4. NETWORK DIAGNOSTICS (Vulnerability: Command Injection)
# ----------------------------------------------------
@app.route('/diagnostics', methods=['GET', 'POST'])
def diagnostics():
    output = None
    if request.method == 'POST':
        host = request.form.get('host', '127.0.0.1')
        command_type = request.form.get('type', 'ping')

        if command_type == 'ping':
            # VULNERABLE: OS Command Injection via unescaped string in os.popen / shell execution
            cmd = f"ping -c 1 {host}"
        else:
            cmd = f"nslookup {host}"
        
        print(f"[DEBUG Command Execution]: {cmd}")
        try:
            output = subprocess.check_output(cmd, shell=True, stderr=subprocess.STDOUT, text=True)
        except subprocess.CalledProcessError as e:
            output = e.output

    return render_template('diagnostics.html', output=output)

# ----------------------------------------------------
# 5. PROFILE & BADGE (Vulnerabilities: SSTI + Insecure Deserialization)
# ----------------------------------------------------
@app.route('/profile', methods=['GET', 'POST'])
def profile():
    if not session.get('user_id'):
        return redirect(url_for('login'))
    
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)).fetchone()
    badge_html = None

    if request.method == 'POST':
        badge_template = request.form.get('badge_template', '')
        conn.execute("UPDATE users SET badge_template = ? WHERE id = ?", (badge_template, session['user_id']))
        conn.commit()
        return redirect(url_for('profile'))

    # VULNERABLE: Server-Side Template Injection (SSTI)
    if user and user['badge_template']:
        try:
            badge_html = render_template_string(user['badge_template'], user=user)
        except Exception as e:
            badge_html = f"Template Rendering Error: {e}"

    conn.close()
    return render_template('profile.html', user=user, badge_html=badge_html)

@app.route('/profile/import', methods=['POST'])
def profile_import():
    """
    VULNERABLE: Insecure Deserialization using Python `pickle`
    Expects a base64 encoded pickle payload representing user preferences/settings object.
    """
    data = request.form.get('backup_payload', '')
    message = None
    try:
        raw_bytes = base64.b64decode(data)
        # Dangerous deserialization!
        config_obj = pickle.loads(raw_bytes)
        message = f"Successfully imported settings object: {config_obj}"
    except Exception as e:
        message = f"Deserialization Error: {str(e)}"
    
    return render_template('profile.html', import_message=message)

# ----------------------------------------------------
# 6. FILE STORAGE & DOWNLOAD (Vulnerability: Path Traversal)
# ----------------------------------------------------
@app.route('/files')
def files():
    upload_dir = os.path.join(app.root_path, 'uploads')
    file_list = os.listdir(upload_dir) if os.path.exists(upload_dir) else []
    return render_template('files.html', files=file_list)

@app.route('/download')
def download():
    # VULNERABLE: Arbitrary File Read / Path Traversal
    filename = request.args.get('file', '')
    file_path = os.path.join(app.root_path, 'uploads', filename)
    print(f"[DEBUG Path Traversal target]: {file_path}")

    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
            content = f.read()
        return Response(content, mimetype='text/plain')
    except Exception as e:
        return f"File Error: {str(e)}", 404

# ----------------------------------------------------
# 7. USER MANAGEMENT (Vulnerability: IDOR & Broken Access Control)
# ----------------------------------------------------
@app.route('/user/<int:user_id>')
def view_user(user_id):
    # VULNERABLE: IDOR (Insecure Direct Object Reference)
    # Any user can view private user data of any other user_id without authorization check
    conn = get_db()
    user = conn.execute("SELECT id, username, email, role, bio, badge_template FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    
    if not user:
        return "User not found", 404
        
    return jsonify(dict(user))

@app.route('/admin/users')
def admin_users():
    # VULNERABLE: Missing Authorization Check / Broken Access Control
    # Endpoint accessible without checking if session user is an admin!
    conn = get_db()
    users = conn.execute("SELECT id, username, email, role FROM users").fetchall()
    conn.close()
    return render_template('admin.html', users=users)

@app.route('/admin/users/delete/<int:user_id>', methods=['POST', 'GET'])
def admin_delete_user(user_id):
    # VULNERABLE: Unauthenticated privilege escalation / user deletion
    conn = get_db()
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin_users'))

# ----------------------------------------------------
# 8. DEBUG CONFIG (Vulnerability: Hardcoded Secrets Exposure)
# ----------------------------------------------------
@app.route('/debug/config')
def debug_config():
    # VULNERABLE: Sensitive Information Disclosure
    return jsonify({
        "SECRET_KEY": app.config.get("SECRET_KEY"),
        "AWS_ACCESS_KEY_ID": app.config.get("AWS_ACCESS_KEY_ID"),
        "AWS_SECRET_ACCESS_KEY": app.config.get("AWS_SECRET_ACCESS_KEY"),
        "ADMIN_PASSCODE": app.config.get("ADMIN_PASSCODE"),
        "DATABASE_URI": app.config.get("DATABASE_URI")
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
