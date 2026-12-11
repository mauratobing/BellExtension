"""Generate 30 SIMULATED B2B customers (fictional names, random attributes)."""
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).parent
rng = np.random.default_rng(7)

NAMES = [
    ("MNC-001", "Halcyon Consumer Group"), ("MNC-002", "Corvalis Pharma"),
    ("MNC-003", "Vantara Motors"), ("MNC-004", "Meridian Logistics International"),
    ("MNC-005", "Northbridge Capital Group"), ("SMA-001", "Redbourne Mail & Parcel"),
    ("SMA-002", "MetroLink Transport Authority"), ("SMA-003", "Solent Airports Group"),
    ("SMA-004", "Castlebridge Broadcasting"), ("SMA-005", "Ashford Mutual Insurance"),
    ("PUB-001", "Bramwell University"), ("PUB-002", "Alderford NHS Trust"),
    ("PUB-003", "Fenwick Borough Council"), ("PUB-004", "Kesteven Fire & Rescue"),
    ("PUB-005", "Department for Digital Infrastructure"), ("PSE-001", "Ferncliff Construction"),
    ("PSE-002", "Ravenswood Properties"), ("PSE-003", "Blackwood & Hale Advisory"),
    ("PSE-004", "Thistle & Vine Retail"), ("PSE-005", "Harborview Hotels Group"),
    ("ENU-001", "Northfield Renewables"), ("ENU-002", "Kettering Energy Services"),
    ("ENU-003", "Silverburn Water"), ("ENU-004", "Cairnholm Grid Networks"),
    ("ENU-005", "Draymoor Power"), ("SME-001", "Millbrook Foods"),
    ("SME-002", "Aldercroft Creative Studio"), ("SME-003", "National Windscreens & Glass"),
    ("SME-004", "Hartlow Precision Manufacturing"), ("SME-005", "Greenbank Local Stores"),
]
SCALE = {"MNC": (8, 40, 500, 2000), "SMA": (4, 20, 300, 1000), "PUB": (3, 15, 200, 800),
         "PSE": (2, 10, 100, 500), "ENU": (3, 15, 200, 800), "SME": (1, 5, 50, 200)}
TRIGGERS = ["new_site_opened", "regional_expansion", "traffic_growth", "contract_renewal",
            "sla_breach", "security_incident"]
# Simulated telemetry behaviour (a stand-in for real monitoring data)
PATTERNS = ["stable", "mild_degrading", "severe_degrading", "volatile"]
PATTERN_P = [0.5, 0.2, 0.2, 0.1]

customers = []
for cid, name in NAMES:
    lo_s, hi_s, lo_b, hi_b = SCALE[cid[:3]]
    customers.append({
        "customer_id": cid,
        "customer_name": name,
        "segment": cid[:3],
        "site_count": int(rng.integers(lo_s, hi_s + 1)),
        "contracted_bandwidth_mbps": int(rng.integers(lo_b, hi_b + 1)),
        "latency_sla_target_ms": int(rng.choice([20, 30, 40, 50, 80])),
        "service_maturity": str(rng.choice(["Basic", "Intermediate", "Advanced"], p=[.3, .4, .3])),
        "trigger_type": str(rng.choice(TRIGGERS)),
        "simulated_telemetry_pattern": str(rng.choice(PATTERNS, p=PATTERN_P)),
    })
(HERE / "data" / "customers.json").write_text(json.dumps(customers, indent=2), encoding="utf-8")
print(f"wrote {len(customers)} customers")
