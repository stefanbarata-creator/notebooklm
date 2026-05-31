import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "portfolio.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS portfolio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL UNIQUE,
                shares REAL NOT NULL DEFAULT 0,
                avg_cost REAL NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                action TEXT NOT NULL,  -- 'BUY' or 'SELL'
                shares REAL NOT NULL,
                price REAL NOT NULL,
                total REAL NOT NULL,
                reasoning TEXT,
                executed_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS picks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                action TEXT NOT NULL,  -- 'BUY', 'SELL', 'HOLD', 'WATCH'
                confidence INTEGER,
                reasoning TEXT,
                claude_analysis TEXT,
                price_at_pick REAL,
                picked_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS wallet (
                id INTEGER PRIMARY KEY DEFAULT 1,
                cash REAL NOT NULL DEFAULT 100000.0,
                updated_at TEXT DEFAULT (datetime('now'))
            );

            INSERT OR IGNORE INTO wallet (id, cash) VALUES (1, 100000.0);
        """)


def get_wallet():
    with get_conn() as conn:
        row = conn.execute("SELECT cash FROM wallet WHERE id=1").fetchone()
        return row["cash"] if row else 100000.0


def update_wallet(cash):
    with get_conn() as conn:
        conn.execute(
            "UPDATE wallet SET cash=?, updated_at=datetime('now') WHERE id=1",
            (cash,),
        )


def get_portfolio():
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM portfolio WHERE shares > 0 ORDER BY symbol"
        ).fetchall()


def get_position(symbol):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM portfolio WHERE symbol=?", (symbol,)
        ).fetchone()


def upsert_position(symbol, shares, avg_cost):
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT * FROM portfolio WHERE symbol=?", (symbol,)
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE portfolio SET shares=?, avg_cost=? WHERE symbol=?",
                (shares, avg_cost, symbol),
            )
        else:
            conn.execute(
                "INSERT INTO portfolio (symbol, shares, avg_cost) VALUES (?,?,?)",
                (symbol, shares, avg_cost),
            )


def record_trade(symbol, action, shares, price, reasoning=""):
    total = shares * price
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO trades (symbol, action, shares, price, total, reasoning) VALUES (?,?,?,?,?,?)",
            (symbol, action, shares, price, total, reasoning),
        )
    return total


def save_pick(symbol, action, confidence, reasoning, claude_analysis, price):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO picks (symbol, action, confidence, reasoning, claude_analysis, price_at_pick)
               VALUES (?,?,?,?,?,?)""",
            (symbol, action, confidence, reasoning, claude_analysis, price),
        )


def get_recent_picks(limit=20):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM picks ORDER BY picked_at DESC LIMIT ?", (limit,)
        ).fetchall()


def get_recent_trades(limit=30):
    with get_conn() as conn:
        return conn.execute(
            "SELECT * FROM trades ORDER BY executed_at DESC LIMIT ?", (limit,)
        ).fetchall()
