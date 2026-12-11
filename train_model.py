"""Generate 200 SIMULATED training customers, train logistic regression, save model."""
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from risk_model import FEATURES, OBS_DAYS, OUT_DAYS, TOTAL_DAYS, breached, extract_features, generate_series

HERE = Path(__file__).parent
rng = np.random.default_rng(42)
PATTERNS = ["stable", "mild_degrading", "severe_degrading", "volatile"]

rows = []
for _ in range(200):
    target = float(rng.choice([20, 30, 40, 50, 80]))
    mbps = int(rng.integers(50, 2000))
    sites = int(rng.integers(1, 41))
    maturity = str(rng.choice(["Basic", "Intermediate", "Advanced"]))
    pattern = str(rng.choice(PATTERNS))
    lat, bw = generate_series(target, rng.uniform(30, 65), pattern, TOTAL_DAYS, rng)
    feats = extract_features(lat[:OBS_DAYS], bw[:OBS_DAYS], target, mbps, sites, maturity)
    feats["breached_next_30d"] = breached(lat[OBS_DAYS:], bw[OBS_DAYS:], target)
    rows.append(feats)

df = pd.DataFrame(rows)
df.to_csv(HERE / "data" / "training_data.csv", index=False)
X, y = df[FEATURES], df["breached_next_30d"]
print(f"training rows={len(df)}, breach rate={y.mean():.0%}")

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)
scaler = StandardScaler().fit(X_tr)
models = {
    "LogisticRegression": LogisticRegression(max_iter=1000),
    "RandomForest": RandomForestClassifier(n_estimators=200, random_state=42),
}
for name, m in models.items():
    m.fit(scaler.transform(X_tr), y_tr)
    p = m.predict(scaler.transform(X_te))
    print(f"{name:19s} acc={accuracy_score(y_te, p):.3f} prec={precision_score(y_te, p):.3f} "
          f"rec={recall_score(y_te, p):.3f} f1={f1_score(y_te, p):.3f}")
print("LR confusion matrix (held-out):\n", confusion_matrix(y_te, models["LogisticRegression"].predict(scaler.transform(X_te))))

lr = models["LogisticRegression"]
print("\nLR coefficients (standardised):")
for f, c in sorted(zip(FEATURES, lr.coef_[0]), key=lambda t: -abs(t[1])):
    print(f"  {f:38s} {c:+.3f}")

joblib.dump(lr, HERE / "risk_model.joblib")
joblib.dump(scaler, HERE / "risk_scaler.joblib")
