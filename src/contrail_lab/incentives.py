"""Illustrative incentive screening, with Decimal money and idempotent local records.

This consumes a hypothetical verifier's assessment. It does not verify atmospheric
causality or establish legal eligibility. All output amounts are simulation estimates.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_DOWN
import hashlib
import json
import sqlite3


def utc(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timezone-aware timestamps required")
    return dt.astimezone(timezone.utc)


def nonnegative(value: str) -> Decimal:
    d = Decimal(str(value))
    if not d.is_finite() or d < 0:
        raise ValueError("Expected a finite nonnegative value")
    return d


@dataclass(frozen=True)
class Policy:
    version: str = "illustrative-v0"
    metric: str = "GWP100"
    usd_per_tonne: str = "20.00"
    per_flight_cap_usd: str = "250.00"
    admin_allowance_usd: str = "20.00"


def assess(e: dict, policy: Policy) -> dict:
    required = ["flight_id", "operator_id", "baseline_frozen_at", "recommendation_at", "departure_at",
                "baseline_hash", "forecast_hash", "trajectory_hash", "methodology_version", "metric",
                "review_status", "reviewer_id", "evidence_complete", "additionality_confirmed",
                "extra_fuel_included", "net_benefit_lower_bound_kg_co2e", "incremental_cost_usd"]
    missing = [k for k in required if k not in e or e[k] is None or e[k] == ""]
    if missing:
        return {"status": "hold", "amount_usd": "0.00", "reasons": ["missing:"+",".join(missing)]}
    reasons = []
    baseline, recommendation, departure = map(utc, [e["baseline_frozen_at"], e["recommendation_at"], e["departure_at"]])
    if not baseline <= recommendation < departure:
        reasons.append("baseline_or_recommendation_not_predeparture")
    for key in ["baseline_hash", "forecast_hash", "trajectory_hash"]:
        if not isinstance(e[key], str) or len(e[key]) != 64 or any(c not in "0123456789abcdef" for c in e[key]):
            reasons.append("invalid_" + key)
    if e["metric"] != policy.metric:
        reasons.append("incompatible_climate_metric")
    if e["review_status"] != "approved":
        reasons.append("independent_review_incomplete")
    for key in ["evidence_complete", "additionality_confirmed", "extra_fuel_included"]:
        if e[key] is not True:
            reasons.append(key + "_not_confirmed")
    benefit = Decimal(str(e["net_benefit_lower_bound_kg_co2e"]))
    if not benefit.is_finite():
        raise ValueError("Non-finite climate benefit")
    if benefit <= 0:
        reasons.append("no_positive_conservative_net_benefit")
    cost = nonnegative(e["incremental_cost_usd"])
    rate, cap, admin = map(nonnegative, [policy.usd_per_tonne, policy.per_flight_cap_usd, policy.admin_allowance_usd])
    result = {"flight_id": str(e["flight_id"]), "operator_id": str(e["operator_id"]),
              "policy_version": policy.version, "metric": policy.metric, "reasons": reasons,
              "status": "hold" if reasons else "simulation_eligible",
              "amount_usd": "0.00"}
    if not reasons:
        amount = min(cost + admin, cap, benefit / Decimal(1000) * rate)
        result["amount_usd"] = str(amount.quantize(Decimal("0.01"), rounding=ROUND_DOWN))
    return result


def record_assessment(db_path: str, evidence: dict, policy: Policy) -> dict:
    """Same evidence+policy replay is idempotent; changed record requires manual revision.

    Unique flight_id is intentionally conservative. A production registry needs
    segment/benefit overlap detection and an append-only adjustment event model.
    """
    result = assess(evidence, policy)
    if "flight_id" not in result:
        return result
    canonical = json.dumps({"evidence": evidence, "policy": asdict(policy)}, sort_keys=True, separators=(",", ":"))
    fingerprint = hashlib.sha256(canonical.encode()).hexdigest()
    with sqlite3.connect(db_path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS assessments (flight_id TEXT PRIMARY KEY, fingerprint TEXT NOT NULL, result_json TEXT NOT NULL)")
        db.execute("BEGIN IMMEDIATE")
        previous = db.execute("SELECT fingerprint,result_json FROM assessments WHERE flight_id=?", (result["flight_id"],)).fetchone()
        if previous:
            if previous[0] != fingerprint:
                raise ValueError("Existing flight assessment differs; explicit reviewed revision required")
            return json.loads(previous[1])
        db.execute("INSERT INTO assessments VALUES (?,?,?)", (result["flight_id"], fingerprint, json.dumps(result, sort_keys=True)))
    return result
