import os
import json
import anthropic
from market_data import get_multi_stock_summary, get_price, WATCHLIST
from database import (
    get_portfolio, get_wallet, update_wallet,
    upsert_position, record_trade, save_pick, get_position
)

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """You are an AI stock portfolio manager. Your job is to analyze stocks and make buy/sell/hold decisions.

You manage a paper trading portfolio (simulated money, no real funds at risk).
You aim to beat the S&P 500 over time by identifying high-conviction opportunities.

For each analysis run you will receive:
- Current cash balance
- Current portfolio holdings
- Market data for a watchlist of stocks

Respond ONLY with a JSON array of decisions. Each decision has:
{
  "symbol": "TICKER",
  "action": "BUY" | "SELL" | "HOLD" | "WATCH",
  "confidence": 1-10,
  "shares": <number, only for BUY/SELL, null for HOLD/WATCH>,
  "reasoning": "<2-3 sentence rationale>",
  "thesis": "<one line investment thesis>"
}

Rules:
- Never invest more than 15% of total portfolio value in one stock
- Keep at least 10% of total portfolio in cash
- BUY means buy that many shares now
- SELL means sell that many shares from current holdings
- Only SELL what you actually hold
- Be decisive — pick 1-3 stocks to act on per run
- Prioritize quality over quantity
"""


def build_prompt(cash: float, portfolio_rows, market_summary: str) -> str:
    holdings = []
    for row in portfolio_rows:
        price = get_price(row["symbol"]) or row["avg_cost"]
        market_val = price * row["shares"]
        pnl = (price - row["avg_cost"]) * row["shares"]
        holdings.append(
            f"  {row['symbol']}: {row['shares']} shares @ avg ${row['avg_cost']:.2f}"
            f" | current ${price:.2f} | value ${market_val:.2f} | P&L ${pnl:+.2f}"
        )

    portfolio_text = "\n".join(holdings) if holdings else "  (empty — no positions)"
    total_value = cash + sum(
        (get_price(r["symbol"]) or r["avg_cost"]) * r["shares"] for r in portfolio_rows
    )

    return f"""Current date: {__import__('datetime').date.today()}

PORTFOLIO STATUS:
Cash available: ${cash:,.2f}
Total portfolio value: ${total_value:,.2f}

Holdings:
{portfolio_text}

MARKET DATA (watchlist):
{market_summary}

Analyze the above and provide your trading decisions as a JSON array.
Focus on the best 1-3 opportunities. Be specific about share counts."""


def run_ai_picks() -> list[dict]:
    portfolio_rows = list(get_portfolio())
    cash = get_wallet()
    market_summary = get_multi_stock_summary(WATCHLIST)
    prompt = build_prompt(cash, portfolio_rows, market_summary)

    response = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()

    # Extract JSON from response (may have markdown fences)
    if "```" in raw:
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    decisions = json.loads(raw)

    results = []
    for dec in decisions:
        symbol = dec.get("symbol", "").upper()
        action = dec.get("action", "WATCH").upper()
        shares = dec.get("shares") or 0
        confidence = dec.get("confidence", 5)
        reasoning = dec.get("reasoning", "")
        thesis = dec.get("thesis", "")
        full_analysis = f"{thesis}\n\n{reasoning}"

        price = get_price(symbol)
        if price is None:
            dec["error"] = "Could not fetch price"
            results.append(dec)
            continue

        save_pick(symbol, action, confidence, reasoning, full_analysis, price)

        if action == "BUY" and shares > 0:
            cost = shares * price
            current_cash = get_wallet()
            if cost <= current_cash:
                existing = get_position(symbol)
                if existing:
                    new_shares = existing["shares"] + shares
                    new_avg = (
                        (existing["shares"] * existing["avg_cost"]) + cost
                    ) / new_shares
                else:
                    new_shares = shares
                    new_avg = price
                upsert_position(symbol, new_shares, new_avg)
                update_wallet(current_cash - cost)
                record_trade(symbol, "BUY", shares, price, reasoning)
                dec["executed"] = True
                dec["execution_price"] = price
            else:
                dec["executed"] = False
                dec["error"] = "Insufficient cash"

        elif action == "SELL" and shares > 0:
            existing = get_position(symbol)
            if existing and existing["shares"] >= shares:
                proceeds = shares * price
                new_shares = existing["shares"] - shares
                upsert_position(symbol, new_shares, existing["avg_cost"])
                current_cash = get_wallet()
                update_wallet(current_cash + proceeds)
                record_trade(symbol, "SELL", shares, price, reasoning)
                dec["executed"] = True
                dec["execution_price"] = price
            else:
                dec["executed"] = False
                dec["error"] = "Insufficient shares to sell"

        results.append(dec)

    return results
