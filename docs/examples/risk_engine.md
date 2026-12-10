from risk_engine import RiskEngine

def evaluate_portfolios(portfolios):
    engine = RiskEngine(0.5)  # 50% confidence
    risks = []
    for portfolio in portfolios:
        risk = engine.calculate_risk(portfolio.returns)
        risks.append(risk)
    return risks

# Example portfolios data
portfolios = [
    {"name": "Portfolio A", "returns": [0.02, -0.01, 0.05, -0.03, 0.01, 0.02, 0.05]},
    {"name": "Portfolio B", "returns": [0.01, 0.02, -0.03, 0.05, 0.01, 0.02, 0.05]},
    {"name": "Portfolio C", "returns": [0.02, -0.01, 0.05, -0.03, 0.01, 0.02, 0.05]}
]
risks = evaluate_portfolios(portfolios)
print("Risk levels for each portfolio:")
for i, risk in enumerate(risks):
    print(f"  {portfolios[i]['name']}: {risk}")
