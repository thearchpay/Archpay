import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.vault import VaultEngine, _vault
from app.services.collateral import CollateralRegistry
from app.services.risk import RiskController
from app.services.liquidation import LiquidationEngine
from app.config import Config


def setup_function():
    _vault.total_deposited_sol = 0.0
    _vault.total_borrowed_sol = 0.0
    _vault.interest_accrued_sol = 0.0
    _vault.lenders = {}


# --- vault ---
def test_deposit_and_available():
    v = VaultEngine(Config)
    v.deposit("a", 100.0)
    v.deposit("b", 50.0)
    assert v.vault.total_deposited_sol == 150.0
    assert v.vault.available_sol == 150.0


def test_utilization_and_variable_rate():
    v = VaultEngine(Config)
    v.deposit("a", 100.0)
    v.draw(50.0)
    assert abs(v.vault.utilization - 0.5) < 1e-9
    assert v.variable_rate() > 0


def test_cannot_draw_more_than_available():
    v = VaultEngine(Config)
    v.deposit("a", 10.0)
    try:
        v.draw(20.0)
        assert False
    except ValueError:
        pass


def test_withdraw_blocked_when_lent_out():
    v = VaultEngine(Config)
    v.deposit("a", 100.0)
    v.draw(80.0)
    try:
        v.withdraw("a", 50.0)  # only 20 free
        assert False
    except ValueError:
        pass


def test_settle_grows_pool_with_interest():
    v = VaultEngine(Config)
    v.deposit("a", 100.0)
    v.draw(50.0)
    v.settle(50.0, 2.0)
    assert v.vault.total_borrowed_sol == 0.0
    assert v.vault.interest_accrued_sol == 2.0
    assert v.vault.total_deposited_sol == 102.0


# --- collateral ---
def test_collateral_whitelist():
    reg = CollateralRegistry()
    assert reg.is_approved("WIF")
    assert not reg.is_approved("DOGE")


def test_memecoins_have_lower_ltv_than_bluechips():
    reg = CollateralRegistry()
    assert reg.get("WIF").base_ltv < reg.get("SOL").base_ltv


# --- risk ---
def test_risk_rejects_oversized_loan():
    risk = RiskController(Config)
    try:
        risk.check_loan(99999.0, "WIF", {}, 0.0)
        assert False
    except ValueError:
        pass


def test_risk_caps_single_asset_share():
    risk = RiskController(Config)
    # established book that's entirely WIF; adding more breaches the 40% cap
    try:
        risk.check_loan(300.0, "WIF", {"WIF": 500.0}, 500.0)
        assert False
    except ValueError:
        pass


def test_risk_allows_diversified_loan():
    risk = RiskController(Config)
    risk.check_loan(50.0, "JUP", {"WIF": 500.0}, 500.0)  # should not raise


def test_risk_dormant_on_small_book():
    risk = RiskController(Config)
    # below MIN_BOOK_FOR_SHARE_CAP the concentration cap doesn't apply
    risk.check_loan(50.0, "WIF", {}, 0.0)  # should not raise


# --- liquidation ---
def test_health_factor_and_liquidatable():
    liq = LiquidationEngine(Config)
    # $1000 collateral, $950 debt, threshold 0.85 → health < 1
    assert liq.is_liquidatable(1000.0, 950.0)
    assert not liq.is_liquidatable(1000.0, 500.0)


def test_seize_includes_penalty_and_bonus():
    liq = LiquidationEngine(Config)
    seized = liq.seize_amount_usd(1000.0, 0.10)
    assert seized > 1000.0
