import os
import re
import sqlite3
from flask import Flask, flash, redirect, render_template, request, session
from flask_session import Session
from werkzeug.security import check_password_hash, generate_password_hash

from helpers import apology, login_required, lookup, usd

# Custom SQL class matching cs50.SQL API using standard sqlite3
class SQL:
    def __init__(self, connection_string):
        self.db_path = connection_string.replace("sqlite:///", "")
        # Initialize database schemas if database file is empty or missing
        if not os.path.exists(self.db_path) or os.path.getsize(self.db_path) == 0:
            self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        try:
            schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
            if os.path.exists(schema_path):
                with open(schema_path, "r") as f:
                    conn.executescript(f.read())
                conn.commit()
        finally:
            conn.close()

    def execute(self, query, *args, **kwargs):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        db = conn.cursor()
        
        # Convert named parameters (:param) to standard sqlite ? parameterization
        pattern = re.compile(r":([a-zA-Z0-9_]+)")
        matches = pattern.findall(query)
        
        binds = []
        if matches:
            query = pattern.sub("?", query)
            for m in matches:
                if m in kwargs:
                    binds.append(kwargs[m])
                elif args and isinstance(args[0], dict) and m in args[0]:
                    binds.append(args[0][m])
                else:
                    raise ValueError(f"Missing bind parameter: {m}")
        else:
            binds = args

        try:
            db.execute(query, binds)
            upper_query = query.strip().upper()
            if upper_query.startswith("SELECT"):
                rows = db.fetchall()
                result = [dict(row) for row in rows]
            else:
                conn.commit()
                if upper_query.startswith("INSERT"):
                    result = db.lastrowid
                else:
                    result = db.rowcount
            return result
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()


# Configure application
app = Flask(__name__)

# Custom USD formatting filter
app.jinja_env.filters["usd"] = usd

# Configure session to use server-side filesystem sessions
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)

# Initialize database mapping
db = SQL("sqlite:///finance.db")


@app.after_request
def after_request(response):
    """Ensure responses aren't cached"""
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Expires"] = 0
    response.headers["Pragma"] = "no-cache"
    return response


@app.route("/")
@login_required
def index():
    """Show portfolio of stocks"""
    user_id = session["user_id"]
    
    # Query database for user's stock holdings
    rows = db.execute(
        "SELECT symbol, SUM(shares) as total_shares FROM transactions WHERE user_id = :user_id GROUP BY symbol HAVING total_shares > 0",
        user_id=user_id
    )
    
    # Retrieve user's cash balance
    user_rows = db.execute("SELECT cash FROM users WHERE id = :user_id", user_id=user_id)
    cash = user_rows[0]["cash"]
    
    portfolio = []
    grand_total = cash
    
    for row in rows:
        symbol = row["symbol"]
        shares = row["total_shares"]
        quote = lookup(symbol)
        if quote:
            price = quote["price"]
            total_value = shares * price
            grand_total += total_value
            portfolio.append({
                "symbol": symbol,
                "name": quote["name"],
                "shares": shares,
                "price": price,
                "total": total_value
            })
            
    return render_template("index.html", portfolio=portfolio, cash=cash, total=grand_total)


@app.route("/buy", methods=["GET", "POST"])
@login_required
def buy():
    """Buy shares of stock"""
    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares_str = request.form.get("shares")
        
        if not symbol:
            return apology("must provide symbol", 400)
            
        quote = lookup(symbol)
        if not quote:
            return apology("invalid symbol", 400)
            
        if not shares_str:
            return apology("must provide shares", 400)
            
        try:
            shares = float(shares_str)
            if not shares.is_integer() or shares <= 0:
                raise ValueError
            shares = int(shares)
        except ValueError:
            return apology("shares must be a positive integer", 400)
            
        price = quote["price"]
        cost = price * shares
        user_id = session["user_id"]
        
        user_rows = db.execute("SELECT cash FROM users WHERE id = :user_id", user_id=user_id)
        cash = user_rows[0]["cash"]
        
        if cash < cost:
            return apology("insufficient funds", 400)
            
        # Deduct purchase cost from cash
        db.execute("UPDATE users SET cash = cash - :cost WHERE id = :user_id", cost=cost, user_id=user_id)
        
        # Log transaction
        db.execute(
            "INSERT INTO transactions (user_id, symbol, shares, price) VALUES (:user_id, :symbol, :shares, :price)",
            user_id=user_id, symbol=quote["symbol"], shares=shares, price=price
        )
        
        flash(f"Successfully bought {shares} shares of {quote['symbol']}!")
        return redirect("/")
    else:
        return render_template("buy.html")


@app.route("/history")
@login_required
def history():
    """Show history of transactions"""
    user_id = session["user_id"]
    transactions = db.execute(
        "SELECT symbol, shares, price, transacted FROM transactions WHERE user_id = :user_id ORDER BY transacted DESC",
        user_id=user_id
    )
    return render_template("history.html", transactions=transactions)


@app.route("/login", methods=["GET", "POST"])
def login():
    """Log user in"""
    session.clear()

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if not username:
            return apology("must provide username", 403)
        elif not password:
            return apology("must provide password", 403)

        # Retrieve user profile
        rows = db.execute("SELECT * FROM users WHERE username = :username", username=username)

        # Verify password correctness
        if len(rows) != 1 or not check_password_hash(rows[0]["hash"], password):
            return apology("invalid username and/or password", 403)

        # Store session identity
        session["user_id"] = rows[0]["id"]
        return redirect("/")
    else:
        return render_template("login.html")


@app.route("/logout")
def logout():
    """Log user out"""
    session.clear()
    return redirect("/")


@app.route("/quote", methods=["GET", "POST"])
@login_required
def quote():
    """Get stock quote."""
    if request.method == "POST":
        symbol = request.form.get("symbol")
        if not symbol:
            return apology("must provide symbol", 400)
            
        quote = lookup(symbol)
        if not quote:
            return apology("invalid symbol", 400)
            
        return render_template("quoted.html", quote=quote)
    else:
        return render_template("quote.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    """Register user"""
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        confirmation = request.form.get("confirmation")
        
        if not username:
            return apology("must provide username", 400)
        if not password:
            return apology("must provide password", 400)
        if password != confirmation:
            return apology("passwords must match", 400)
            
        # Ensure unique username
        rows = db.execute("SELECT * FROM users WHERE username = :username", username=username)
        if len(rows) > 0:
            return apology("username already taken", 400)
            
        # Create hashed password credentials and insert user
        password_hash = generate_password_hash(password)
        user_id = db.execute(
            "INSERT INTO users (username, hash) VALUES (:username, :hash)",
            username=username, hash=password_hash
        )
        
        session["user_id"] = user_id
        flash("Registration successful!")
        return redirect("/")
    else:
        return render_template("register.html")


@app.route("/sell", methods=["GET", "POST"])
@login_required
def sell():
    """Sell shares of stock"""
    user_id = session["user_id"]
    
    # Retrieve user's active holdings
    rows = db.execute(
        "SELECT symbol, SUM(shares) as total_shares FROM transactions WHERE user_id = :user_id GROUP BY symbol HAVING total_shares > 0",
        user_id=user_id
    )
    
    if request.method == "POST":
        symbol = request.form.get("symbol")
        shares_str = request.form.get("shares")
        
        if not symbol:
            return apology("must provide symbol", 400)
            
        shares_owned = 0
        for r in rows:
            if r["symbol"] == symbol.upper():
                shares_owned = r["total_shares"]
                break
                
        if shares_owned == 0:
            return apology("stock not owned", 400)
            
        if not shares_str:
            return apology("must provide shares", 400)
            
        try:
            shares = float(shares_str)
            if not shares.is_integer() or shares <= 0:
                raise ValueError
            shares = int(shares)
        except ValueError:
            return apology("shares must be a positive integer", 400)
            
        if shares > shares_owned:
            return apology("insufficient shares owned", 400)
            
        quote = lookup(symbol)
        price = quote["price"]
        revenue = price * shares
        
        # Credit user's cash balance
        db.execute("UPDATE users SET cash = cash + :revenue WHERE id = :user_id", revenue=revenue, user_id=user_id)
        
        # Log negative shares transaction (sale)
        db.execute(
            "INSERT INTO transactions (user_id, symbol, shares, price) VALUES (:user_id, :symbol, :shares, :price)",
            user_id=user_id, symbol=symbol.upper(), shares=-shares, price=price
        )
        
        flash(f"Successfully sold {shares} shares of {symbol.upper()}!")
        return redirect("/")
    else:
        return render_template("sell.html", symbols=[r["symbol"] for r in rows])


if __name__ == "__main__":
    app.run(debug=True)
