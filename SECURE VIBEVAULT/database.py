import sqlite3
import os

DB_FILE = "vibevault.db"

def init_db():
    if os.path.exists(DB_FILE):
        os.remove(DB_FILE)
        
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            email TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            bio TEXT,
            badge_template TEXT
        )
    ''')

    # Create notes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            is_private BOOLEAN DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    ''')

    # Create files table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            uploaded_by INTEGER
        )
    ''')

    # Seed users
    cursor.execute("INSERT INTO users (username, password, email, role, bio, badge_template) VALUES (?, ?, ?, ?, ?, ?)",
                   ('admin', 'AdminVibePassword#2026', 'admin@vibevault.local', 'admin', 'System Administrator', 'Hello {{ user.username }}, welcome back Admin!'))
    
    cursor.execute("INSERT INTO users (username, password, email, role, bio, badge_template) VALUES (?, ?, ?, ?, ?, ?)",
                   ('alice', 'alice123', 'alice@vibevault.local', 'user', 'Frontend Vibe Developer', 'Developer: {{ user.username }}'))

    cursor.execute("INSERT INTO users (username, password, email, role, bio, badge_template) VALUES (?, ?, ?, ?, ?, ?)",
                   ('bob', 'bob_secure_99', 'bob@vibevault.local', 'user', 'Security Enthusiast & Tester', 'Member: {{ user.username }}'))

    # Seed notes
    cursor.execute("INSERT INTO notes (user_id, title, content, is_private) VALUES (?, ?, ?, ?)",
                   (1, 'CONFIDENTIAL: Server Infrastructure Passwords', 'Production DB Master Key: FLAG{SQL_INJECTION_MASTER_KEY_99812}', 1))
    cursor.execute("INSERT INTO notes (user_id, title, content, is_private) VALUES (?, ?, ?, ?)",
                   (2, 'Vibe Coding Blueprint', 'Building next-gen UI with Tailwind CSS and Flask!', 0))
    cursor.execute("INSERT INTO notes (user_id, title, content, is_private) VALUES (?, ?, ?, ?)",
                   (3, 'Penetration Testing Ideas', 'Need to audit command execution and SSTI endpoints.', 0))

    conn.commit()
    conn.close()
    print("Database initialized successfully.")

if __name__ == '__main__':
    init_db()
