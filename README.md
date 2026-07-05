# 📈 C$50 Finance - Full-Stack Stock Portfolio Manager

[![Flask](https://img.shields.io/badge/Flask-3.0-black?logo=flask)](https://flask.palletsprojects.com/)
[![SQLite3](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite)](https://www.sqlite.org/)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?logo=bootstrap)](https://getbootstrap.com/)
[![License MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

A full-stack MVC stock trading simulation application. Users can register profiles, log in securely, query live market prices, buy and sell shares using virtual cash ($10,000 start), and review a complete ledger transaction history.

---

## 🏗️ Architectural Highlights
- **MVC Architecture**: Designed using the Model-View-Controller design pattern, utilizing Flask routers as controllers, SQLite3 as the data layer, and Jinja2 templates for the view engine.
- **Secure Authentication**: Credentials are encrypted using Werkzeug's `generate_password_hash` (utilizing robust PBKDF2 with SHA256) and verified via secure server-side session cookies.
- **Relational Schema**: Implements structured SQLite tables for user records and transaction ledgers, utilizing foreign keys, unique indices, and SQLite parameterized queries to prevent SQL injections.
- **Live Stock Queries & Fallbacks**: Features real-time stock lookup querying Yahoo Finance's API, with an integrated local mock stock database to allow robust offline operation or graceful degradation if API rate limits are hit.
- **Sleek Glassmorphic Frontend**: Custom UI design featuring a modern dark theme, CSS custom variables, frosted glass panels, and neomorphic card accents.

---

## ⚖️ Architectural Design Decisions & Trade-offs
- **Bypassing Heavy ORMs (Why not SQLAlchemy?)**: In production systems, Object-Relational Mappers (ORMs) like SQLAlchemy are standard to accelerate development speed. For this reference implementation, ORMs were intentionally bypassed to demonstrate a **deep, fundamental mastery of raw SQL query compilation**. This choice highlights manual management of transactional consistency, explicit relational design, schema design, and direct mitigation of SQL Injection vulnerabilities via parameterized statement queries (`db.execute("SELECT ... WHERE user_id = ?", user_id)`) from scratch.

---

## 🛠️ Technology Stack
- **Backend**: Python, Flask, Flask-Session, SQLite3
- **Frontend**: HTML5, CSS3, Jinja2, Bootstrap 5
- **Security**: Cryptographic password hashing (Werkzeug)

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- pip

### Run Locally
1. **Clone the repository:**
   ```bash
   git clone https://github.com/sudo-sadhu/flask-finance-portfolio.git
   cd flask-finance-portfolio
   ```
2. **Install dependencies:**
   ```bash
   pip3 install -r requirements.txt
   ```
3. **Run the application:**
   ```bash
   flask run
   ```
4. **Open in browser:**
   Navigate to `http://127.0.0.1:5000`.

---

## 📄 License
This project is open-source and available under the [MIT License](LICENSE).
