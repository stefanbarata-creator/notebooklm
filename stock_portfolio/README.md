# AI Stock Portfolio

An AI-powered stock portfolio that uses Claude to auto-pick stocks, execute paper trades, and track performance — inspired by AI portfolio accounts on X.

## Features

- **Claude AI picks stocks** from a curated watchlist each run using real market data
- **Paper trading** — $100,000 virtual starting balance, no real money involved
- **Real-time prices** via yfinance
- **Full trade history** with Claude's reasoning for every decision
- **Dark-themed web dashboard** showing P&L, holdings, and AI picks

## Setup

```bash
cd stock_portfolio
pip install -r requirements.txt
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
python app.py
```

Then open http://localhost:5000

## How It Works

1. Click **Run AI Picks** on the dashboard
2. Claude fetches live market data for the watchlist
3. Claude analyzes technicals, fundamentals, and momentum
4. Decisions (BUY/SELL/HOLD/WATCH) are returned with confidence scores and reasoning
5. BUY/SELL orders are executed automatically against the paper wallet

## Watchlist

The default watchlist includes: AAPL, MSFT, NVDA, GOOGL, AMZN, META, TSLA, AMD, PLTR, SNOW, CRWD, NET, SHOP, COIN, MSTR, SPY, QQQ, ARKK, SOFI, HOOD

You can customize this in `market_data.py`.

## Rules Claude Follows

- Never invest more than 15% of portfolio value in one stock
- Keep at least 10% in cash
- Makes 1–3 decisive moves per run
- Full reasoning provided for every decision

## Environment Variables

| Variable | Description |
|---|---|
| `ANTHROPIC_API_KEY` | Your Anthropic API key (required) |
| `PORT` | Web server port (default: 5000) |
