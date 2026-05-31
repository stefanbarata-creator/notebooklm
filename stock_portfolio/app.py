import os
import sys
import json
from datetime import datetime, date
from flask import Flask, render_template, jsonify, request, redirect, url_for
from dotenv import load_dotenv

load_dotenv()

sys.path.insert(0, os.path.dirname(__file__))

from database import (
    init_db, get_portfolio, get_wallet, get_recent_picks,
    get_recent_trades, get_position
)
from market_data import get_price, get_stock_info, WATCHLIST

app = Flask(__name__)


def portfolio_with_prices():
    rows = get_portfolio()
    holdings = []
    total_market_value = 0.0
    total_cost = 0.0

    for row in rows:
        price = get_price(row["symbol"])
        if price is None:
            price = row["avg_cost"]
        market_val = price * row["shares"]
        cost_basis = row["avg_cost"] * row["shares"]
        pnl = market_val - cost_basis
        pnl_pct = (pnl / cost_basis * 100) if cost_basis else 0
        total_market_value += market_val
        total_cost += cost_basis
        holdings.append({
            "symbol": row["symbol"],
            "shares": row["shares"],
            "avg_cost": row["avg_cost"],
            "current_price": price,
            "market_value": round(market_val, 2),
            "pnl": round(pnl, 2),
            "pnl_pct": round(pnl_pct, 2),
        })

    return holdings, round(total_market_value, 2), round(total_cost, 2)


@app.route("/")
def index():
    cash = get_wallet()
    holdings, total_mv, total_cost = portfolio_with_prices()
    total_value = cash + total_mv
    total_pnl = total_value - 100000.0
    total_pnl_pct = (total_pnl / 100000.0) * 100

    recent_picks = [dict(p) for p in get_recent_picks(10)]
    recent_trades = [dict(t) for t in get_recent_trades(10)]

    return render_template(
        "index.html",
        cash=cash,
        holdings=holdings,
        total_value=total_value,
        total_mv=total_mv,
        total_pnl=total_pnl,
        total_pnl_pct=total_pnl_pct,
        recent_picks=recent_picks,
        recent_trades=recent_trades,
        today=date.today().strftime("%B %d, %Y"),
    )


@app.route("/api/run-picks", methods=["POST"])
def run_picks():
    try:
        from ai_picker import run_ai_picks
        results = run_ai_picks()
        return jsonify({"success": True, "decisions": results})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/portfolio")
def api_portfolio():
    cash = get_wallet()
    holdings, total_mv, _ = portfolio_with_prices()
    return jsonify({
        "cash": cash,
        "holdings": holdings,
        "total_value": cash + total_mv,
    })


@app.route("/api/picks")
def api_picks():
    picks = [dict(p) for p in get_recent_picks(20)]
    return jsonify(picks)


@app.route("/api/trades")
def api_trades():
    trades = [dict(t) for t in get_recent_trades(30)]
    return jsonify(trades)


@app.route("/api/watchlist")
def api_watchlist():
    data = []
    for sym in WATCHLIST:
        price = get_price(sym)
        data.append({"symbol": sym, "price": price})
    return jsonify(data)


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
