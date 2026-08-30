# ⚡ VibeVault: OWASP Top 10 Web Security & Patching Lab

**VibeVault** is a full-stack Python/Flask web application designed for learning, hacking, mending, and documenting OWASP Top 10 security vulnerabilities.

---

## 📁 Repository Directory Structure

```
.
├── VULNERABLE VIBEVAULT/    # Vulnerable target web app (OWASP Top 10 flaws embedded)
├── SECURE VIBEVAULT/        # Hardened & patched web app version
├── git_automation.py        # Automated git staging, committing, and pushing script
├── .gitignore               # Ignored files (virtualenvs, DBs, cache)
├── LICENSE                  # MIT License
└── README.md                # Main repository guide
```

---

## 🚀 Getting Started

### Prerequisites
Ensure Python 3 and Flask are installed:
```bash
pip install flask
```

### Running the Vulnerable App
```bash
cd "VULNERABLE VIBEVAULT"
python3 database.py
python3 app.py
```
Open **`http://127.0.0.1:5000`** in your browser.

### Running the Secure (Patched) App
```bash
cd "SECURE VIBEVAULT"
python3 database.py
python3 app.py
```
Open **`http://127.0.0.1:5000`** in your browser.

---

## 🎯 OWASP Top 10 Vulnerabilities Matrix

| Vulnerability | Vulnerable Path / Route | Remediation / Fix |
|---|---|---|
| **SQL Injection (SQLi)** | `POST /login`, `GET /notes?search=` | Parameterized SQL queries (`cursor.execute(..., (val,))`) |
| **OS Command Injection** | `POST /diagnostics` | Parameter list without `shell=True` (`subprocess.check_output([...])`) |
| **Server-Side Template Injection (SSTI)** | `POST /profile` | Standard parameterized Jinja2 templates (`render_template`) |
| **Insecure Deserialization** | `POST /profile/import` | Safe data formats like JSON instead of `pickle` |
| **Path Traversal** | `GET /download?file=` | Path sanitization (`secure_filename`) & boundary checks |
| **Broken Access Control & IDOR** | `GET /user/<id>`, `GET /admin/users` | Session authentication & role decorators (`@admin_required`) |
| **Hardcoded Secrets** | `config.py`, `GET /debug/config` | Environment variables (`os.environ.get`) & removed debug route |
| **Stored XSS** | `POST /notes/create` | Escaping user inputs (removing `| safe` filter in templates) |

---

## 🛠️ Git Automation Helper

To stage, commit, and push your work automatically:
```bash
chmod +x git_automation.py
./git_automation.py "Your custom commit message"
```

---

## 📄 License
This project is licensed under the [MIT License](LICENSE).
