from ..config import Config
from ..utils import safe_div


class LiquidationEngine:
    """Computes loan health and decides when a position can be liquidated.

    health_factor = (collateral_value * liquidation_threshold) / debt_value
    A loan is liquidatable once health_factor < 1.0.
    """

    def __init__(self, config=Config):
        self.config = config

    def health_factor(self, collateral_value_usd: float, debt_value_usd: float) -> float:
        liq_value = collateral_value_usd * self.config.LIQUIDATION_THRESHOLD
        return safe_div(liq_value, debt_value_usd, default=float("inf"))

    def is_liquidatable(self, collateral_value_usd: float, debt_value_usd: float) -> bool:
        return self.health_factor(collateral_value_usd, debt_value_usd) < 1.0

    def seize_amount_usd(self, debt_value_usd: float, asset_liq_bonus: float) -> float:
        """How much collateral value a liquidator receives: debt plus penalty
        plus the asset-specific liquidation bonus."""
        penalty = 1.0 + self.config.LIQUIDATION_PENALTY + asset_liq_bonus
        return debt_value_usd * penalty
