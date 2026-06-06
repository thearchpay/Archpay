from flask import Blueprint, jsonify, request
from ..services import registry as R

bp = Blueprint("vault", __name__)


@bp.get("/vault")
def get_vault():
    return jsonify({**R.vault.vault.to_dict(), "variable_rate": round(R.vault.variable_rate(), 4)})


@bp.post("/vault/deposit")
def deposit():
    d = request.get_json(force=True) or {}
    try:
        v = R.vault.deposit(d["wallet"], float(d["amount_sol"]))
        return jsonify(v.to_dict()), 201
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400


@bp.post("/vault/withdraw")
def withdraw():
    d = request.get_json(force=True) or {}
    try:
        v = R.vault.withdraw(d["wallet"], float(d["amount_sol"]))
        return jsonify(v.to_dict())
    except (KeyError, ValueError) as e:
        return jsonify({"error": str(e)}), 400
