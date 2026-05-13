"""
Mock data for the Wealth Advisor Assistant.
Simulates client financial records, transactions, and CRM data.
"""

CLIENTS = {
    "C001": {
        "id": "C001",
        "name": "Anand Jaiswar",
        "age": 42,
        "risk_profile": "moderate",
        "portfolio_value": 1_250_000.00,
        "annual_income": 320_000.00,
        "investment_goals": ["retirement", "children_education"],
        "advisor": "Rahul Mehta",
    },
    "C002": {
        "id": "C002",
        "name": "Rohit Sharma",
        "age": 58,
        "risk_profile": "conservative",
        "portfolio_value": 3_800_000.00,
        "annual_income": 180_000.00,
        "investment_goals": ["retirement", "wealth_preservation"],
        "advisor": "Rahul Mehta",
    },
    "C003": {
        "id": "C003",
        "name": "Ishan Kishan",
        "age": 31,
        "risk_profile": "aggressive",
        "portfolio_value": 420_000.00,
        "annual_income": 210_000.00,
        "investment_goals": ["wealth_growth", "home_purchase"],
        "advisor": "Sonia Gupta",
    },
}

TRANSACTIONS = {
    "C001": [
        {"date": "2025-04-01", "type": "buy",  "asset": "NIFTY50 ETF",   "amount": 50_000,    "category": "equity"},
        {"date": "2025-04-05", "type": "sell", "asset": "Gold ETF",      "amount": 120_000,   "category": "commodity"},
        {"date": "2025-04-10", "type": "buy",  "asset": "US Tech Fund",  "amount": 200_000,   "category": "international"},
        {"date": "2025-04-15", "type": "buy",  "asset": "Govt Bonds",    "amount": 30_000,    "category": "debt"},
        {"date": "2025-04-20", "type": "sell", "asset": "HDFC Bank",     "amount": 850_000,   "category": "equity"},   # anomaly: large sell
        {"date": "2025-04-22", "type": "buy",  "asset": "Crypto Fund",   "amount": 400_000,   "category": "alternative"},  # anomaly: outside profile
        {"date": "2025-05-01", "type": "buy",  "asset": "NIFTY50 ETF",   "amount": 55_000,    "category": "equity"},
        {"date": "2025-05-08", "type": "buy",  "asset": "Infosys",       "amount": 40_000,    "category": "equity"},
    ],
    "C002": [
        {"date": "2025-04-02", "type": "buy",  "asset": "Govt Bonds",    "amount": 200_000,   "category": "debt"},
        {"date": "2025-04-09", "type": "buy",  "asset": "FD",            "amount": 500_000,   "category": "fixed_deposit"},
        {"date": "2025-04-18", "type": "sell", "asset": "Reliance",      "amount": 90_000,    "category": "equity"},
        {"date": "2025-04-25", "type": "buy",  "asset": "Small Cap Fund","amount": 750_000,   "category": "equity"},  # anomaly: conservative profile, high-risk buy
        {"date": "2025-05-02", "type": "buy",  "asset": "Govt Bonds",    "amount": 150_000,   "category": "debt"},
        {"date": "2025-05-10", "type": "buy",  "asset": "Crypto Fund",   "amount": 600_000,   "category": "alternative"},  # anomaly: very high for conservative
    ],
    "C003": [
        {"date": "2025-04-03", "type": "buy",  "asset": "Nifty MidCap",  "amount": 80_000,    "category": "equity"},
        {"date": "2025-04-11", "type": "buy",  "asset": "US Tech Fund",  "amount": 60_000,    "category": "international"},
        {"date": "2025-04-19", "type": "sell", "asset": "Pharma Fund",   "amount": 45_000,    "category": "equity"},
        {"date": "2025-04-28", "type": "buy",  "asset": "Crypto Fund",   "amount": 90_000,    "category": "alternative"},
        {"date": "2025-05-05", "type": "buy",  "asset": "NIFTY50 ETF",   "amount": 55_000,    "category": "equity"},
    ],
}

PORTFOLIO_HOLDINGS = {
    "C001": {
        "equity": 0.55,
        "debt": 0.20,
        "international": 0.10,
        "commodity": 0.05,
        "alternative": 0.10,
    },
    "C002": {
        "equity": 0.20,
        "debt": 0.55,
        "fixed_deposit": 0.20,
        "alternative": 0.05,
    },
    "C003": {
        "equity": 0.65,
        "international": 0.15,
        "alternative": 0.12,
        "debt": 0.08,
    },
}

MARKET_DATA = {
    "NIFTY50 ETF":    {"ytd_return": 0.112, "volatility": "medium", "category": "equity"},
    "Gold ETF":       {"ytd_return": 0.085, "volatility": "low",    "category": "commodity"},
    "US Tech Fund":   {"ytd_return": 0.178, "volatility": "high",   "category": "international"},
    "Govt Bonds":     {"ytd_return": 0.068, "volatility": "low",    "category": "debt"},
    "Crypto Fund":    {"ytd_return": 0.341, "volatility": "very_high", "category": "alternative"},
    "Small Cap Fund": {"ytd_return": 0.145, "volatility": "high",   "category": "equity"},
    "HDFC Bank":      {"ytd_return": 0.093, "volatility": "medium", "category": "equity"},
    "Infosys":        {"ytd_return": 0.062, "volatility": "medium", "category": "equity"},
    "FD":             {"ytd_return": 0.072, "volatility": "none",   "category": "fixed_deposit"},
    "Nifty MidCap":   {"ytd_return": 0.133, "volatility": "high",   "category": "equity"},
    "Pharma Fund":    {"ytd_return": 0.097, "volatility": "medium", "category": "equity"},
    "Reliance":       {"ytd_return": 0.041, "volatility": "medium", "category": "equity"},
}

RISK_THRESHOLDS = {
    "conservative": {
        "max_equity": 0.35,
        "max_alternative": 0.05,
        "large_transaction": 300_000,
        "allowed_volatility": ["low", "none"],
    },
    "moderate": {
        "max_equity": 0.65,
        "max_alternative": 0.15,
        "large_transaction": 500_000,
        "allowed_volatility": ["low", "none", "medium"],
    },
    "aggressive": {
        "max_equity": 0.85,
        "max_alternative": 0.30,
        "large_transaction": 1_000_000,
        "allowed_volatility": ["low", "none", "medium", "high"],
    },
}