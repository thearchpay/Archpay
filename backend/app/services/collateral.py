from dataclasses import dataclass, field


@dataclass
class Asset:
    """An approved collateral asset and its risk parameters."""
    symbol: str
    kind: str               # "memecoin" | "tokenized_stock" | "bluechip"
    base_ltv: float         # max fraction of value borrowable before credit adjustment
    liq_bonus: float        # extra discount a liquidator gets on this asset
    risk_tier: str          # "low" | "medium" | "high"

    def to_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "kind": self.kind,
            "base_ltv": round(self.base_ltv, 4),
            "liq_bonus": round(self.liq_bonus, 4),
            "risk_tier": self.risk_tier,
        }


# The on-chain whitelist. Memecoins are volatile → low LTV; tokenized stocks and
# bluechips are steadier → higher LTV.
_REGISTRY: dict[str, Asset] = {
    "SOL":   Asset("SOL", "bluechip", 0.70, 0.05, "low"),
    "JUP":   Asset("JUP", "bluechip", 0.55, 0.07, "medium"),
    "WIF":   Asset("WIF", "memecoin", 0.35, 0.10, "high"),
    "BONK":  Asset("BONK", "memecoin", 0.30, 0.12, "high"),
    "AAPLx": Asset("AAPLx", "tokenized_stock", 0.65, 0.06, "low"),
    "TSLAx": Asset("TSLAx", "tokenized_stock", 0.60, 0.07, "medium"),
    "NVDAx": Asset("NVDAx", "tokenized_stock", 0.62, 0.06, "medium"),
}


class CollateralRegistry:
    """Read-only whitelist of approved collateral assets."""

    def get(self, symbol: str) -> Asset:
        asset = _REGISTRY.get(symbol)
        if not asset:
            raise ValueError(f"asset not approved as collateral: {symbol}")
        return asset

    def is_approved(self, symbol: str) -> bool:
        return symbol in _REGISTRY

    def list_all(self) -> list[Asset]:
        return list(_REGISTRY.values())
