from dataclasses import dataclass, field
from ..config import Config
from ..utils import clamp, safe_div


@dataclass
class Vault:
    """A lending vault: lenders deposit SOL, borrowers draw from it.
    Utilization (borrowed / total) drives the variable rate kicker."""
    total_deposited_sol: float = 0.0
    total_borrowed_sol: float = 0.0
    interest_accrued_sol: float = 0.0
    lenders: dict = field(default_factory=dict)  # wallet -> deposited sol

    @property
    def available_sol(self) -> float:
        return max(0.0, self.total_deposited_sol - self.total_borrowed_sol)

    @property
    def utilization(self) -> float:
        return clamp(safe_div(self.total_borrowed_sol, self.total_deposited_sol), 0.0, 1.0)

    def to_dict(self) -> dict:
        return {
            "total_deposited_sol": round(self.total_deposited_sol, 4),
            "total_borrowed_sol": round(self.total_borrowed_sol, 4),
            "available_sol": round(self.available_sol, 4),
            "interest_accrued_sol": round(self.interest_accrued_sol, 6),
            "utilization": round(self.utilization, 4),
            "lenders": len(self.lenders),
        }


# Single protocol vault (module-level so app + tests share it).
_vault = Vault()


class VaultEngine:
    """Manages the shared lending pool and the utilization-based rate kicker."""

    # variable rate adds up to this much APR at 100% utilization
    UTIL_RATE_SLOPE = 0.20

    def __init__(self, config=Config):
        self.config = config
        self.vault = _vault

    def deposit(self, wallet: str, amount_sol: float) -> Vault:
        if amount_sol <= 0:
            raise ValueError("deposit must be positive")
        self.vault.total_deposited_sol += amount_sol
        self.vault.lenders[wallet] = self.vault.lenders.get(wallet, 0.0) + amount_sol
        return self.vault

    def withdraw(self, wallet: str, amount_sol: float) -> Vault:
        held = self.vault.lenders.get(wallet, 0.0)
        if amount_sol <= 0 or amount_sol > held:
            raise ValueError("withdraw exceeds deposited balance")
        if amount_sol > self.vault.available_sol:
            raise ValueError("insufficient free liquidity (funds are lent out)")
        self.vault.lenders[wallet] = held - amount_sol
        self.vault.total_deposited_sol -= amount_sol
        return self.vault

    def variable_rate(self) -> float:
        """Extra APR on top of base, scaling with utilization."""
        return self.vault.utilization * self.UTIL_RATE_SLOPE

    def draw(self, amount_sol: float):
        if amount_sol > self.vault.available_sol:
            raise ValueError("vault has insufficient liquidity for this loan")
        self.vault.total_borrowed_sol += amount_sol

    def settle(self, principal_sol: float, interest_sol: float):
        self.vault.total_borrowed_sol = max(0.0, self.vault.total_borrowed_sol - principal_sol)
        self.vault.interest_accrued_sol += interest_sol
        self.vault.total_deposited_sol += interest_sol  # interest grows the pool for lenders
