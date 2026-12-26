def calculate_risk(request) -> dict:
    direction = request.direction.upper()
    quantity = request.quantity
    gross = (request.exit_price - request.entry) * quantity if direction == "BUY" else (request.entry - request.exit_price) * quantity
    notional_entry = request.entry * quantity
    notional_exit = request.exit_price * quantity
    brokerage = request.brokerage_per_order * 2 + (notional_entry + notional_exit) * request.brokerage_pct / 100
    exchange = (notional_entry + notional_exit) * request.exchange_charges_pct / 100
    sebi = (notional_entry + notional_exit) * request.sebi_charges_pct / 100
    gst = (brokerage + exchange) * request.gst_pct / 100
    stt = notional_exit * request.stt_pct / 100
    slippage = (notional_entry + notional_exit) * request.slippage_pct / 100
    costs = brokerage + exchange + sebi + gst + stt + slippage
    net = gross - costs
    risk = abs(request.entry - request.stop_loss) * quantity
    reward = abs(request.exit_price - request.entry) * quantity
    return {
        "gross_pnl": round(gross, 2), "net_pnl": round(net, 2), "total_estimated_costs": round(costs, 2),
        "potential_loss": round(risk, 2), "potential_profit": round(reward, 2),
        "capital_required": round(notional_entry, 2), "position_value": round(notional_entry, 2),
        "risk_percentage": round(risk / request.capital * 100, 3) if request.capital else 0,
        "return_on_capital": round(net / request.capital * 100, 3) if request.capital else 0,
        "reward_risk_ratio": round(reward / risk, 2) if risk else 0,
    }
