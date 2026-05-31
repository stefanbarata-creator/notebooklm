import yfinance as yf


def get_price(symbol: str) -> float | None:
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.fast_info
        return round(float(info.last_price), 2)
    except Exception:
        return None


def get_stock_info(symbol: str) -> dict:
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        hist = ticker.history(period="1mo")

        price = None
        try:
            price = round(float(ticker.fast_info.last_price), 2)
        except Exception:
            pass

        change_1mo = None
        if not hist.empty and len(hist) >= 2:
            start = hist["Close"].iloc[0]
            end = hist["Close"].iloc[-1]
            change_1mo = round(((end - start) / start) * 100, 2)

        return {
            "symbol": symbol,
            "name": info.get("longName", symbol),
            "price": price,
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "eps": info.get("trailingEps"),
            "52w_high": info.get("fiftyTwoWeekHigh"),
            "52w_low": info.get("fiftyTwoWeekLow"),
            "avg_volume": info.get("averageVolume"),
            "sector": info.get("sector", "Unknown"),
            "change_1mo_pct": change_1mo,
            "summary": info.get("longBusinessSummary", "")[:500],
        }
    except Exception as e:
        return {"symbol": symbol, "error": str(e)}


def get_multi_stock_summary(symbols: list[str]) -> str:
    lines = []
    for sym in symbols:
        info = get_stock_info(sym)
        if "error" in info:
            lines.append(f"{sym}: data unavailable")
            continue
        lines.append(
            f"{sym} ({info.get('name', sym)}): "
            f"Price=${info.get('price')}, "
            f"P/E={info.get('pe_ratio')}, "
            f"Sector={info.get('sector')}, "
            f"1mo change={info.get('change_1mo_pct')}%"
        )
    return "\n".join(lines)


WATCHLIST = [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN",
    "META", "TSLA", "AMD", "PLTR", "SNOW",
    "CRWD", "NET", "SHOP", "COIN", "MSTR",
    "SPY", "QQQ", "ARKK", "SOFI", "HOOD",
]
