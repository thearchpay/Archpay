import math
from dataclasses import dataclass, field
from ..config import Config
from ..utils import clamp, safe_div, utcnow_iso


@dataclass
class CreditProfile:
    """Raw, append-only signals tracked per wallet. The score is derived from
    these — never stored directly — so the formula can evolve without migrations."""
    wallet: str
    wallet_age_days: float = 0.0
    loans_opened: int = 0
    loans_repaid: int = 0
    loans_liquidated: int = 0
    on_time_repayments: int = 0
    late_repayments: int = 0
    total_borrowed_sol: float = 0.0
    # running average of the health factor observed at repayment time
    health_samples: int = 0
    health_sum: float = 0.0
    distinct_collateral: set = field(default_factory=set)

    @property
    def avg_health(self) -> float:
        return safe_div(self.health_sum, self.health_samples, default=0.0)

    def to_dict(self) -> dict:
        d = {
            "wallet": self.wallet,
            "wallet_age_days": round(self.wallet_age_days, 1),
            "loans_opened": self.loans_opened,
            "loans_repaid": self.loans_repaid,
            "loans_liquidated": self.loans_liquidated,
            "on_time_repayments": self.on_time_repayments,
            "late_repayments": self.late_repayments,
            "total_borrowed_sol": round(self.total_borrowed_sol, 4),
            "avg_health": round(self.avg_health, 3),
            "distinct_collateral": sorted(self.distinct_collateral),
        }
        return d


# Module-level store so the running app and tests share one registry.
_profiles: dict[str, CreditProfile] = {}


class CreditEngine:
    """Turns raw wallet behavior into an on-chain credit score (0..MAX) and
    translates that score into concrete borrowing terms (LTV bonus, rate discount).

    Five weighted components:
      repayment   — did they pay back, and on time, without liquidations
      activity    — how many loans they've run (diminishing returns)
      volume      — how much SOL they've borrowed (log-scaled)
      age         — how long the wallet has existed
      collateral  — how safely they manage positions (avg health + diversity)
    """

    # reference points for normalization
    ACTIVITY_REF = 20.0          # ~20 loans saturates the activity component
    VOLUME_REF_SOL = 500.0       # ~500 SOL borrowed saturates the volume component
    AGE_REF_DAYS = 720.0         # ~2 years saturates the age component
    HEALTH_REF = 1.6             # avg health of 1.6+ is "very safe"

    def __init__(self, config=Config):
        self.config = config

    # --- profile access ---
    def get_or_create(self, wallet: str) -> CreditProfile:
        p = _profiles.get(wallet)
        if not p:
            p = CreditProfile(wallet=wallet)
            _profiles[wallet] = p
        return p

    def get(self, wallet: str) -> CreditProfile:
        return self.get_or_create(wallet)

    # --- component scores (each 0..1) ---
    def _repayment_score(self, p: CreditProfile) -> float:
        closed = p.loans_repaid + p.loans_liquidated
        if closed == 0:
            return 0.5  # neutral prior for a fresh wallet
        repaid_ratio = safe_div(p.loans_repaid, closed)
        total_pays = p.on_time_repayments + p.late_repayments
        on_time_ratio = safe_div(p.on_time_repayments, total_pays, default=1.0)
        # liquidations bite hard
        liq_penalty = safe_div(p.loans_liquidated, closed) * 0.5
        return clamp(0.7 * repaid_ratio + 0.3 * on_time_ratio - liq_penalty, 0.0, 1.0)

    def _activity_score(self, p: CreditProfile) -> float:
        # log curve: lots of value early, diminishing later
        return clamp(math.log1p(p.loans_opened) / math.log1p(self.ACTIVITY_REF), 0.0, 1.0)

    def _volume_score(self, p: CreditProfile) -> float:
        return clamp(math.log1p(p.total_borrowed_sol) / math.log1p(self.VOLUME_REF_SOL), 0.0, 1.0)

    def _age_score(self, p: CreditProfile) -> float:
        return clamp(p.wallet_age_days / self.AGE_REF_DAYS, 0.0, 1.0)

    def _collateral_score(self, p: CreditProfile) -> float:
        if p.health_samples == 0:
            return 0.5
        health_part = clamp(p.avg_health / self.HEALTH_REF, 0.0, 1.0)
        diversity = clamp(len(p.distinct_collateral) / 3.0, 0.0, 1.0)
        return clamp(0.8 * health_part + 0.2 * diversity, 0.0, 1.0)

    # --- composite ---
    def components(self, wallet: str) -> dict:
        p = self.get_or_create(wallet)
        return {
            "repayment": round(self._repayment_score(p), 4),
            "activity": round(self._activity_score(p), 4),
            "volume": round(self._volume_score(p), 4),
            "age": round(self._age_score(p), 4),
            "collateral": round(self._collateral_score(p), 4),
        }

    def score(self, wallet: str) -> int:
        p = self.get_or_create(wallet)
        c = self.config
        composite = (
            c.CREDIT_W_REPAYMENT * self._repayment_score(p)
            + c.CREDIT_W_ACTIVITY * self._activity_score(p)
            + c.CREDIT_W_VOLUME * self._volume_score(p)
            + c.CREDIT_W_AGE * self._age_score(p)
            + c.CREDIT_W_COLLATERAL * self._collateral_score(p)
        )
        return int(round(clamp(composite, 0.0, 1.0) * c.CREDIT_MAX_SCORE))

    def tier(self, wallet: str) -> str:
        s = self.score(wallet)
        if s >= 800:
            return "platinum"
        if s >= 650:
            return "gold"
        if s >= 450:
            return "silver"
        return "bronze"

    # --- term adjustments ---
    def ltv_bonus(self, wallet: str) -> float:
        frac = self.score(wallet) / self.config.CREDIT_MAX_SCORE
        return frac * self.config.CREDIT_MAX_LTV_BONUS

    def rate_discount(self, wallet: str) -> float:
        frac = self.score(wallet) / self.config.CREDIT_MAX_SCORE
        return frac * self.config.CREDIT_MAX_RATE_DISCOUNT

    def profile_view(self, wallet: str) -> dict:
        p = self.get_or_create(wallet)
        return {
            **p.to_dict(),
            "score": self.score(wallet),
            "tier": self.tier(wallet),
            "components": self.components(wallet),
            "ltv_bonus": round(self.ltv_bonus(wallet), 4),
            "rate_discount": round(self.rate_discount(wallet), 4),
            "as_of": utcnow_iso(),
        }

    # --- mutations driven by the loan lifecycle ---
    def record_open(self, wallet: str, amount_sol: float, collateral_symbol: str,
                    wallet_age_days: float = None):
        p = self.get_or_create(wallet)
        p.loans_opened += 1
        p.total_borrowed_sol += amount_sol
        p.distinct_collateral.add(collateral_symbol)
        if wallet_age_days is not None:
            p.wallet_age_days = max(p.wallet_age_days, wallet_age_days)

    def record_repay(self, wallet: str, on_time: bool, health_at_repay: float):
        p = self.get_or_create(wallet)
        p.loans_repaid += 1
        if on_time:
            p.on_time_repayments += 1
        else:
            p.late_repayments += 1
        p.health_samples += 1
        p.health_sum += health_at_repay

    def record_liquidation(self, wallet: str):
        p = self.get_or_create(wallet)
        p.loans_liquidated += 1
