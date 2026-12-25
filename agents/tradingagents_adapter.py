def analyze(ticker, date, config, analysts=None):
    from tradingagents.graph.trading_graph import TradingAgentsGraph
    graph = TradingAgentsGraph(selected_analysts=analysts or ["market","news","fundamentals"], config=dict(config), debug=False)
    state, decision = graph.propagate(ticker, date)
    return {"state": state, "decision": decision, "mode": "research_only"}
