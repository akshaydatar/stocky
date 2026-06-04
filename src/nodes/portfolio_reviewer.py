from alpaca.trading.client import TradingClient
from src.config import settings
from src.state import TradingState


def portfolio_reviewer_node(state: TradingState) -> TradingState:
    print("--- PORTFOLIO REVIEW ---")

    trading_client = TradingClient(
        settings.get_alpaca_key(),
        settings.get_alpaca_secret(),
        paper=True,
    )

    account = trading_client.get_account()
    positions = trading_client.get_all_positions()

    equity = float(account.equity or 0)
    cash = float(account.cash or 0)
    buying_power = float(account.buying_power or 0)

    lines = [
        "## Portfolio Status",
        f"**Equity:** ${equity:,.2f}",
        f"**Cash:** ${cash:,.2f}",
        f"**Buying Power:** ${buying_power:,.2f}",
        "",
        "### Current Positions",
    ]

    if positions:
        for p in positions:
            pnl = float(p.unrealized_pl or 0)
            pnl_str = f"+${pnl:,.2f}" if pnl >= 0 else f"-${abs(pnl):,.2f}"
            market_val = float(p.market_value or 0)
            lines.append(
                f"- **{p.symbol}**: {p.qty} shares @ ${market_val:,.2f} (Unrealized P&L: {pnl_str})"
            )
    else:
        lines.append("- No open positions")

    portfolio_report = "\n".join(lines)
    print(portfolio_report)

    return {"portfolio_report": portfolio_report}
