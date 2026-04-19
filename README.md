# VIPER 🐍
### Vulnerability Injection & Penetration Exploit Research

A Flask-based web application that demonstrates common web security vulnerabilities for educational purposes.

## Vulnerabilities Demonstrated

- **SQL Injection** — Vulnerable login form using SQLite
- **Broken Access Control** — Unprotected admin panel (OWASP Top 10 #1)
- **Information Disclosure** — Sensitive URL leaked in HTML comments

## Requirements

- Python 3.7+
- Flask
- fpdf2

## Installation

```bash
pip install flask fpdf2
```

## Run

```bash
python app.py
```

Then open Chrome and go to: `http://localhost:5000`

## Test Credentials

| Username | Password | Role  |
|----------|----------|-------|
| admin    | admin123 | Admin |
| user     | user123  | User  |
| john     | john123  | User  |

## Pages

| URL | Description |
|-----|-------------|
| `/login` | Normal safe login |
| `/sqli` | SQL Injection demo |
| `/dashboard` | User dashboard |
| `/hidden_admin_panel_786` | Unprotected admin panel |

## ⚠️ Disclaimer

This project is for **educational purposes only**.  
Do NOT use these techniques on real systems without authorization.
