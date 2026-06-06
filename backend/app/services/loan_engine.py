from dataclasses import dataclass, field
from ..config import Config
from ..utils import get_logger, new_id, clamp, safe_div, bps, utcnow_iso

log = get_logger("loans")


@dataclass
class Quote:
    collateral_symbol: str
    collateral_amount: float
    collateral_value_usd: float
    effective_ltv: float
    max_borrow_sol: float
    apr: float
    origination_fee_sol: float
    sol_price_usd: float
    credit_score: int
    credit_tier: str

    def to_dict(self) -> dict:
        return {
            "collateral_symbol": self.collateral_symbol,
            "collateral_amount": self.collateral_amount,
            "collateral_value_usd": round(self.collateral_value_usd, 2),
            "effective_ltv": round(self.effective_ltv, 4),
            "max_borrow_sol": round(self.max_borrow_sol, 4),
            "apr": round(self.apr, 4),
            "origination_fee_sol": round(self.origination_fee_sol, 6),
            "sol_price_usd": round(self.sol_price_usd, 2),
            "credit_score": self.credit_score,
            "credit_tier": self.credit_tier,
        }


@dataclass
class Loan:
    id: str
    wallet: str
    collateral_symbol: str
    collateral_amount: float
    principal_sol: float
    apr: float
    fee_sol: float
    opened_at: str
    status: str = "active"          # active | repaid | liquidated
    interest_sol: float = 0.0
    closed_at: str = None
    entry_sol_price: float = 0.0

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "wallet": self.wallet,
            "collateral_symbol": self.collateral_symbol,
            "collateral_amount": self.collateral_amount,
            "principal_sol": round(self.principal_sol, 4),
            "apr": round(self.apr, 4),
            "fee_sol": round(self.fee_sol, 6),
            "interest_sol": round(self.interest_sol, 6),
            "status": self.status,
            "opened_at": self.opened_at,
            "closed_at": self.closed_at,
        }


_loans: dict[str, Loan] = {}


class LoanEngine:
    """Lifecycle of a loan: quote → open → repay / liquidate. Coordinates the
    oracle, collateral whitelist, credit engine, vault, risk controls and
    liquidation logic into a single coherent flow."""

    def __init__(self, solana, collateral, credit, vault, risk, liquidation, config=Config):
        self.solana = solana
        self.collateral = collateral
        self.credit = credit
        self.vault = vault
        self.risk = risk
        self.liquidation = liquidation
        self.config = config

    # --- exposure helpers for risk checks ---
    def _book(self):
        by_asset: dict[str, float] = {}
        total = 0.0
        for ln in _loans.values():
            if ln.status == "active":
                by_asset[ln.collateral_symbol] = by_asset.get(ln.collateral_symbol, 0.0) + ln.principal_sol
                total += ln.principal_sol
        return by_asset, total

    # --- terms ---
    def effective_ltv(self, wallet: str, collateral_symbol: str) -> float:
        asset = self.collateral.get(collateral_symbol)
        bonus = self.credit.ltv_bonus(wallet)
        # bonus is additive but never lets LTV reach the liquidation threshold
        ceiling = self.config.LIQUIDATION_THRESHOLD - 0.02
        return clamp(asset.base_ltv + bonus, 0.0, ceiling)

    def effective_apr(self, wallet: str) -> float:
        base = self.config.BASE_APR + self.vault.variable_rate()
        return base * (1.0 - self.credit.rate_discount(wallet))

    def quote(self, wallet: str, collateral_symbol: str, collateral_amount: float) -> Quote:
        if collateral_amount <= 0:
            raise ValueError("collateral amount must be positive")
        self.collateral.get(collateral_symbol)  # validates whitelist
        px = self.solana.asset_price_usd(collateral_symbol)
        sol_px = self.solana.sol_price_usd()
        value_usd = px * collateral_amount
        ltv = self.effective_ltv(wallet, collateral_symbol)
        max_borrow_usd = value_usd * ltv
        max_borrow_sol = safe_div(max_borrow_usd, sol_px)
        apr = self.effective_apr(wallet)
        fee = bps(max_borrow_sol, self.config.PROTOCOL_FEE_BPS)
        return Quote(
            collateral_symbol=collateral_symbol,
            collateral_amount=collateral_amount,
            collateral_value_usd=value_usd,
            effective_ltv=ltv,
            max_borrow_sol=max_borrow_sol,
            apr=apr,
            origination_fee_sol=fee,
            sol_price_usd=sol_px,
            credit_score=self.credit.score(wallet),
            credit_tier=self.credit.tier(wallet),
        )

    def open(self, wallet: str, collateral_symbol: str, collateral_amount: float,
             borrow_sol: float, wallet_age_days: float = None) -> Loan:
        q = self.quote(wallet, collateral_symbol, collateral_amount)
        if borrow_sol <= 0:
            raise ValueError("borrow amount must be positive")
        if borrow_sol > q.max_borrow_sol + 1e-9:
            raise ValueError(
                f"requested {borrow_sol:.4f} SOL exceeds max borrow {q.max_borrow_sol:.4f} SOL"
            )

        by_asset, total = self._book()
        self.risk.check_loan(borrow_sol, collateral_symbol, by_asset, total)

        self.vault.draw(borrow_sol)
        fee = bps(borrow_sol, self.config.PROTOCOL_FEE_BPS)
        loan = Loan(
            id=new_id("loan"),
            wallet=wallet,
            collateral_symbol=collateral_symbol,
            collateral_amount=collateral_amount,
            principal_sol=borrow_sol,
            apr=q.apr,
            fee_sol=fee,
            opened_at=utcnow_iso(),
            entry_sol_price=q.sol_price_usd,
        )
        _loans[loan.id] = loan
        self.credit.record_open(wallet, borrow_sol, collateral_symbol, wallet_age_days)
        log.info("opened %s: %.4f SOL against %s %s", loan.id, borrow_sol,
                 collateral_amount, collateral_symbol)
        return loan

    def current_health(self, loan: Loan) -> float:
        coll_value = self.solana.asset_price_usd(loan.collateral_symbol) * loan.collateral_amount
        debt_value = (loan.principal_sol + loan.interest_sol) * self.solana.sol_price_usd()
        return self.liquidation.health_factor(coll_value, debt_value)

    def accrue_interest(self, loan: Loan, hours: float) -> float:
        rate = loan.apr * (hours / (365.0 * 24.0))
        delta = loan.principal_sol * rate
        loan.interest_sol += delta
        return delta

    def repay(self, loan_id: str, on_time: bool = True) -> dict:
        loan = self._require(loan_id)
        if loan.status != "active":
            raise ValueError(f"loan is not active (status={loan.status})")
        total_due = loan.principal_sol + loan.interest_sol
        health = self.current_health(loan)
        self.vault.settle(loan.principal_sol, loan.interest_sol)
        loan.status = "repaid"
        loan.closed_at = utcnow_iso()
        self.credit.record_repay(loan.wallet, on_time=on_time, health_at_repay=health)
        log.info("repaid %s: %.4f SOL (interest %.6f)", loan_id, total_due, loan.interest_sol)
        return {"loan_id": loan_id, "repaid_sol": round(total_due, 6),
                "interest_sol": round(loan.interest_sol, 6), "on_time": on_time}

    def liquidate(self, loan_id: str) -> dict:
        loan = self._require(loan_id)
        if loan.status != "active":
            raise ValueError(f"loan is not active (status={loan.status})")
        coll_value = self.solana.asset_price_usd(loan.collateral_symbol) * loan.collateral_amount
        debt_value = (loan.principal_sol + loan.interest_sol) * self.solana.sol_price_usd()
        if not self.liquidation.is_liquidatable(coll_value, debt_value):
            raise ValueError("loan is healthy and cannot be liquidated")
        asset = self.collateral.get(loan.collateral_symbol)
        seized = self.liquidation.seize_amount_usd(debt_value, asset.liq_bonus)
        self.vault.settle(loan.principal_sol, 0.0)
        loan.status = "liquidated"
        loan.closed_at = utcnow_iso()
        self.credit.record_liquidation(loan.wallet)
        log.info("liquidated %s: seized $%.2f", loan_id, seized)
        return {"loan_id": loan_id, "seized_usd": round(seized, 2),
                "health_factor": round(self.liquidation.health_factor(coll_value, debt_value), 3)}

    def get(self, loan_id: str) -> Loan:
        return self._require(loan_id)

    def list_loans(self, wallet: str = None) -> list[Loan]:
        loans = list(_loans.values())
        if wallet:
            loans = [ln for ln in loans if ln.wallet == wallet]
        return loans

    def _require(self, loan_id: str) -> Loan:
        loan = _loans.get(loan_id)
        if not loan:
            raise ValueError(f"loan not found: {loan_id}")
        return loan
