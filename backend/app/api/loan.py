from flask import Blueprint, jsonify, request
from ..services import registry as R

bp = Blueprint("loan", __name__)


@bp.post("/loan/quote")
def quote():
    d = request.get_json(force=True) or {}
    try:
        q = R.loans.quote(d["wallet"], d["collateral_symbol"], float(d["collateral_amount"]))
        return jsonify(q.to_dict())
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/loan/open")
def open_loan():
    d = request.get_json(force=True) or {}
    try:
        loan = R.loans.open(
            d["wallet"], d["collateral_symbol"], float(d["collateral_amount"]),
            float(d["borrow_sol"]), wallet_age_days=d.get("wallet_age_days"),
        )
        return jsonify(loan.to_dict()), 201
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/loan/plan")
def plan():
    d = request.get_json(force=True) or {}
    try:
        return jsonify(R.planner.plan(d["wallet"], d["message"]))
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/loan/<loan_id>/repay")
def repay(loan_id):
    d = request.get_json(silent=True) or {}
    try:
        return jsonify(R.loans.repay(loan_id, on_time=bool(d.get("on_time", True))))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/loan/<loan_id>/liquidate")
def liquidate(loan_id):
    try:
        return jsonify(R.loans.liquidate(loan_id))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400


@bp.get("/loan/<loan_id>")
def get_loan(loan_id):
    try:
        loan = R.loans.get(loan_id)
        return jsonify({**loan.to_dict(), "health_factor": round(R.loans.current_health(loan), 3)})
    except ValueError as e:
        return jsonify({"error": str(e)}), 404


@bp.get("/loan/list")
def list_loans():
    wallet = request.args.get("wallet")
    return jsonify([ln.to_dict() for ln in R.loans.list_loans(wallet)])
