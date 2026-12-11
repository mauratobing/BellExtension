"""Shared simulation + feature code, used by both training and inference."""
import numpy as np

TOTAL_DAYS = 90      # full simulated horizon; trend progress is always day / TOTAL_DAYS
OBS_DAYS = 60        # observation window (features)
OUT_DAYS = 30        # outcome window (label), strictly after observation


def generate_series(target_ms, bw_base_pct, pattern, days, rng, total_days=TOTAL_DAYS):
    """Daily latency (ms) and bandwidth (% of contracted). `total_days` keeps the trend
    rate identical between training and inference (avoids out-of-range extrapolation)."""
    base = target_ms * rng.uniform(0.5, 0.8)
    t = np.arange(days) / total_days
    lat_noise_sd = base * 0.05
    if pattern == "stable":
        lat, bw = base * (1 + 0 * t), bw_base_pct + 0 * t
    elif pattern == "mild_degrading":
        lat, bw = base * (1 + 0.25 * t), bw_base_pct + 15 * t
    elif pattern == "severe_degrading":
        lat, bw = base * (1 + 0.9 * t), bw_base_pct + 40 * t
    else:  # volatile
        lat, bw = base * (1 + 0.1 * t), bw_base_pct + 5 * t
        lat_noise_sd = base * 0.18
    lat = lat + rng.normal(0, lat_noise_sd, days)
    bw = bw + rng.normal(0, 3, days)
    return np.clip(lat, 1, None), np.clip(bw, 0, 100)


def breached(lat, bw, target_ms):
    """Label: 3+ days over the latency target OR 3+ days over 85% of contracted bandwidth."""
    return int((lat > target_ms).sum() >= 3 or (bw > 85).sum() >= 3)


def slope(y):
    return float(np.polyfit(np.arange(len(y)), y, 1)[0])


FEATURES = [
    "current_latency_margin_pct", "last_7d_avg_latency_ms", "last_30d_avg_latency_ms",
    "latency_trend_slope_30d", "latency_volatility_30d", "bandwidth_trend_slope_30d",
    "last_7d_avg_bandwidth_pct", "pct_days_over_latency_threshold_14d",
    "pct_days_bandwidth_over_85pct_14d", "contracted_bandwidth_mbps",
    "latency_sla_target_ms", "site_count", "service_maturity_advanced",
]


def extract_features(lat, bw, target_ms, contracted_mbps, site_count, maturity):
    """Features from the observation window only."""
    l7, l30, l14, b14 = lat[-7:], lat[-30:], lat[-14:], bw[-14:]
    return {
        "current_latency_margin_pct": (target_ms - l7.mean()) / target_ms * 100,
        "last_7d_avg_latency_ms": l7.mean(),
        "last_30d_avg_latency_ms": l30.mean(),
        "latency_trend_slope_30d": slope(l30),
        "latency_volatility_30d": l30.std(),
        "bandwidth_trend_slope_30d": slope(bw[-30:]),
        "last_7d_avg_bandwidth_pct": bw[-7:].mean(),
        "pct_days_over_latency_threshold_14d": (l14 > target_ms).mean() * 100,
        "pct_days_bandwidth_over_85pct_14d": (b14 > 85).mean() * 100,
        "contracted_bandwidth_mbps": contracted_mbps,
        "latency_sla_target_ms": target_ms,
        "site_count": site_count,
        "service_maturity_advanced": int(maturity == "Advanced"),
    }
