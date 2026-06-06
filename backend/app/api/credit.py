from flask import Blueprint, jsonify, request
from ..services import registry as R

bp = Blueprint("credit", __name__)


@bp.get("/credit/<wallet>")
def get_credit(wallet):
    return jsonify(R.credit.profile_view(wallet))


@bp.post("/credit/simulate")
def simulate_credit():
    """Preview how a hypothetical profile would score — useful for the UI
    'what improves my score' explainer. Does not persist anything."""
    data = request.get_json(force=True) or {}
    from ..services.credit import CreditProfile, CreditEngine
    p = CreditProfile(
        wallet="sim",
        wallet_age_days=float(data.get("wallet_age_days", 0)),
        loans_opened=int(data.get("loans_opened", 0)),
        loans_repaid=int(data.get("loans_repaid", 0)),
        loans_liquidated=int(data.get("loans_liquidated", 0)),
        on_time_repayments=int(data.get("on_time_repayments", 0)),
        late_repayments=int(data.get("late_repayments", 0)),
        total_borrowed_sol=float(data.get("total_borrowed_sol", 0)),
    )
    p.health_samples = int(data.get("health_samples", 0))
    p.health_sum = float(data.get("avg_health", 0)) * p.health_samples
    p.distinct_collateral = set(data.get("distinct_collateral", []))

    eng = CreditEngine()
    # temporarily place the sim profile so the engine can read it
    from ..services import credit as credit_mod
    credit_mod._profiles["sim"] = p
    try:
        view = eng.profile_view("sim")
    finally:
        credit_mod._profiles.pop("sim", None)
    return jsonify(view)
