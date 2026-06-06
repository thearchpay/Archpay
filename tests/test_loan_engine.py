import sys, os
from unittest.mock import MagicMock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.solana_client import SolanaClient
from app.services.collateral import CollateralRegistry
from app.services.credit import CreditEngine, _profiles
from app.services.vault import VaultEngine, _vault
from app.services.risk import RiskController
from app.services.liquidation import LiquidationEngine
from app.services.loan_engine import LoanEngine, _loans
from app.config import Config


def setup_function():
    _profiles.clear()
    _loans.clear()
    _vault.total_deposited_sol = 0.0
    _vault.total_borrowed_sol = 0.0
    _vault.interest_accrued_sol = 0.0
    _vault.lenders = {}


def make(sol_price=150.0, wif_price=2.40):
    sol = MagicMock(spec=SolanaClient)
    prices = {"SOL": sol_price, "WIF": wif_price, "JUP": 0.85, "AAPLx": 220.0}
    sol.sol_price_usd.return_value = sol_price
    sol.asset_price_usd.side_effect = lambda s: prices.get(s, 1.0)
    eng = LoanEngine(sol, CollateralRegistry(), CreditEngine(Config),
                     VaultEngine(Config), RiskController(Config),
                     LiquidationEngine(Config), Config)
    eng.vault.deposit("lender", 2000.0)
    return eng, sol


def test_quote_positive_and_uses_ltv():
    eng, _ = make()
    q = eng.quote("w", "WIF", 10000)  # 10k WIF * 2.40 = $24k
    assert q.collateral_value_usd == 24000.0
    assert q.max_borrow_sol > 0
    assert 0 < q.effective_ltv < 1


def test_quote_rejects_unapproved_asset():
    eng, _ = make()
    try:
        eng.quote("w", "DOGE", 10)
        assert False
    except ValueError:
        pass


def test_open_draws_from_vault_and_records_credit():
    eng, _ = make()
    before = eng.vault.vault.available_sol
    q = eng.quote("w", "WIF", 10000)
    loan = eng.open("w", "WIF", 10000, q.max_borrow_sol * 0.5)
    assert loan.status == "active"
    assert eng.vault.vault.available_sol < before
    assert _profiles["w"].loans_opened == 1


def test_cannot_borrow_above_max():
    eng, _ = make()
    q = eng.quote("w", "WIF", 10000)
    try:
        eng.open("w", "WIF", 10000, q.max_borrow_sol * 2)
        assert False
    except ValueError:
        pass


def test_repay_closes_loan_and_builds_credit():
    eng, _ = make()
    q = eng.quote("w", "WIF", 10000)
    loan = eng.open("w", "WIF", 10000, q.max_borrow_sol * 0.5)
    eng.accrue_interest(loan, hours=24 * 30)
    res = eng.repay(loan.id, on_time=True)
    assert res["interest_sol"] > 0
    assert eng.loans.get if False else eng.get(loan.id).status == "repaid"
    assert _profiles["w"].loans_repaid == 1


def test_interest_accrues_with_time():
    eng, _ = make()
    q = eng.quote("w", "WIF", 10000)
    loan = eng.open("w", "WIF", 10000, q.max_borrow_sol * 0.5)
    d1 = eng.accrue_interest(loan, hours=24)
    d2 = eng.accrue_interest(loan, hours=24)
    assert d1 > 0 and abs(d1 - d2) < 1e-9


def test_healthy_loan_not_liquidatable():
    eng, _ = make()
    q = eng.quote("w", "WIF", 10000)
    loan = eng.open("w", "WIF", 10000, q.max_borrow_sol * 0.3)
    try:
        eng.liquidate(loan.id)
        assert False
    except ValueError:
        pass


def test_price_crash_enables_liquidation():
    eng, sol = make()
    q = eng.quote("w", "WIF", 10000)
    loan = eng.open("w", "WIF", 10000, q.max_borrow_sol)  # max LTV
    sol.asset_price_usd.side_effect = lambda s: {"WIF": 1.00, "SOL": 150.0}.get(s, 1.0)
    res = eng.liquidate(loan.id)
    assert res["seized_usd"] > 0
    assert eng.get(loan.id).status == "liquidated"
    assert _profiles["w"].loans_liquidated == 1


def test_credit_improves_terms_end_to_end():
    eng, _ = make()
    base = eng.quote("grower", "WIF", 10000)
    for _ in range(8):
        ln = eng.open("grower", "WIF", 10000, base.max_borrow_sol * 0.4, wallet_age_days=600)
        eng.accrue_interest(ln, hours=240)
        eng.repay(ln.id, on_time=True)
    improved = eng.quote("grower", "WIF", 10000)
    assert improved.effective_ltv > base.effective_ltv
    assert improved.apr < base.apr
    assert improved.credit_score > base.credit_score


def test_fee_is_charged():
    eng, _ = make()
    q = eng.quote("w", "WIF", 10000)
    loan = eng.open("w", "WIF", 10000, q.max_borrow_sol * 0.5)
    assert loan.fee_sol > 0
