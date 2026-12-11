"""Score the 30 simulated customers and write data/risk_scores.json."""
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

from risk_model import FEATURES, OBS_DAYS, TOTAL_DAYS, extract_features, generate_series

HERE = Path(__file__).parent
model = joblib.load(HERE / "risk_model.joblib")
scaler = joblib.load(HERE / "risk_scaler.joblib")
customers = json.loads((HERE / "data" / "customers.json").read_text(encoding="utf-8"))

LABELS = {
    "current_latency_margin_pct": "thin latency margin vs SLA target",
    "latency_volatility_30d": "unstable latency",
    "bandwidth_trend_slope_30d": "rising bandwidth usage",
    "latency_sla_target_ms": "strict latency SLA target",
    "pct_days_over_latency_threshold_14d": "recent days over the latency target",
    "last_7d_avg_bandwidth_pct": "high recent bandwidth utilisation",
    "pct_days_bandwidth_over_85pct_14d": "recent days above 85% bandwidth",
    "latency_trend_slope_30d": "rising latency trend",
}
# Only cite a factor if the raw value is genuinely worrying (avoids contradictory text)
CONCERNING = {
    "current_latency_margin_pct": lambda v: v < 25,
    "latency_volatility_30d": lambda v: v > 3,
    "bandwidth_trend_slope_30d": lambda v: v > 0.05,
    "latency_sla_target_ms": lambda v: v <= 30,
    "pct_days_over_latency_threshold_14d": lambda v: v > 0,
    "last_7d_avg_bandwidth_pct": lambda v: v > 70,
    "pct_days_bandwidth_over_85pct_14d": lambda v: v > 0,
    "latency_trend_slope_30d": lambda v: v > 0.05,
}


def describe(f, v):
    return {
        "current_latency_margin_pct": f"latency margin is only {v:.0f}% below target" if v >= 0 else f"latency is {abs(v):.0f}% above target",
        "latency_volatility_30d": f"latency swings by about {v:.1f} ms day to day",
        "bandwidth_trend_slope_30d": f"bandwidth use is rising {v:.2f} points/day",
        "latency_sla_target_ms": f"the SLA target is a tight {v:.0f} ms",
        "pct_days_over_latency_threshold_14d": f"latency exceeded target on {v:.0f}% of the last 14 days",
        "last_7d_avg_bandwidth_pct": f"bandwidth averaged {v:.0f}% of contracted capacity this week",
        "pct_days_bandwidth_over_85pct_14d": f"bandwidth was above 85% on {v:.0f}% of the last 14 days",
        "latency_trend_slope_30d": f"latency is trending up {v:.2f} ms/day",
    }[f]


coef = model.coef_[0]
out = []
for i, c in enumerate(customers):
    rng = np.random.default_rng(1000 + i)
    lat, bw = generate_series(c["latency_sla_target_ms"], rng.uniform(30, 65),
                              c["simulated_telemetry_pattern"], OBS_DAYS, rng, total_days=TOTAL_DAYS)
    feats = extract_features(lat, bw, c["latency_sla_target_ms"], c["contracted_bandwidth_mbps"],
                             c["site_count"], c["service_maturity"])
    x = pd.DataFrame([feats])[FEATURES]
    z = scaler.transform(x)[0]
    prob = float(model.predict_proba(scaler.transform(x))[0, 1])
    tier = "High" if prob >= 0.6 else "Medium" if prob >= 0.3 else "Low"

    reasons = []
    if prob >= 0.3:
        contrib = sorted(((coef[j] * z[j], FEATURES[j]) for j in range(len(FEATURES))), reverse=True)
        for val, f in contrib:
            if val > 0 and f in CONCERNING and CONCERNING[f](feats[f]):
                reasons.append((f, feats[f]))
            if len(reasons) == 3:
                break
    if reasons:
        explanation = f"{tier} risk ({prob:.0%} chance of breach in 30 days): " + "; ".join(describe(f, v) for f, v in reasons) + "."
        driver = LABELS[reasons[0][0]]
    elif prob >= 0.3:
        explanation = f"{tier} risk ({prob:.0%}): a combination of smaller factors, none individually dominant."
        driver = "combination of smaller factors"
    else:
        explanation = f"Low risk ({prob:.0%} chance of breach in 30 days): metrics are healthy."
        driver = "No significant risk factors identified."

    out.append({
        "customer_id": c["customer_id"], "customer_name": c["customer_name"],
        "risk_score_pct": round(prob * 100, 1), "risk_tier": tier,
        "driving_factor": driver, "risk_explanation": explanation,
        "current_latency_margin_pct": round(feats["current_latency_margin_pct"], 1),
        "latency_trend_slope_30d": round(feats["latency_trend_slope_30d"], 3),
        "last_7d_avg_bandwidth_pct": round(feats["last_7d_avg_bandwidth_pct"], 1),
        "last_7d_avg_latency_ms": round(feats["last_7d_avg_latency_ms"], 1),
        "latency_sla_target_ms": c["latency_sla_target_ms"],
    })

out.sort(key=lambda r: -r["risk_score_pct"])
(HERE / "data" / "risk_scores.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
counts = pd.Series([r["risk_tier"] for r in out]).value_counts().to_dict()
print("tiers:", counts)
for r in out:
    print(f'{r["customer_id"]}  {r["customer_name"][:30]:30s} {r["risk_score_pct"]:5.1f}%  {r["risk_tier"]:6s} margin={r["current_latency_margin_pct"]:6.1f}%  bw7d={r["last_7d_avg_bandwidth_pct"]:5.1f}%')
