from flask import Blueprint, jsonify
from ..services import registry as R
from ..config import Config

bp = Blueprint("market", __name__)


@bp.get("/market")
def market():
    return jsonify({
        "base_apr": Config.BASE_APR,
        "variable_rate": round(R.vault.variable_rate(), 4),
        "liquidation_threshold": Config.LIQUIDATION_THRESHOLD,
        "liquidation_penalty": Config.LIQUIDATION_PENALTY,
        "protocol_fee_bps": Config.PROTOCOL_FEE_BPS,
        "vault": R.vault.vault.to_dict(),
        "sol_price_usd": round(R.solana.sol_price_usd(), 2),
    })


@bp.get("/collateral")
def collateral():
    out = []
    for a in R.collateral.list_all():
        d = a.to_dict()
        d["price_usd"] = round(R.solana.asset_price_usd(a.symbol), 6)
        out.append(d)
    return jsonify(out)
