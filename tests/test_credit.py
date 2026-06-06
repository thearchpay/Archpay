import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.credit import CreditEngine, CreditProfile, _profiles
from app.config import Config


def setup_function():
    _profiles.clear()


def test_fresh_wallet_is_bronze_with_neutral_priors():
    eng = CreditEngine(Config)
    s = eng.score("new")
    assert 0 <= s <= Config.CREDIT_MAX_SCORE
    assert eng.tier("new") in {"bronze", "silver"}


def test_clean_repayments_raise_score():
    eng = CreditEngine(Config)
    before = eng.score("w")
    for _ in range(8):
        eng.record_open("w", 20.0, "WIF", wallet_age_days=500)
        eng.record_repay("w", on_time=True, health_at_repay=1.7)
    after = eng.score("w")
    assert after > before


def test_liquidations_hurt_score():
    eng = CreditEngine(Config)
    # wallet A: all clean. wallet B: same activity but liquidations
    for _ in range(5):
        eng.record_open("clean", 20.0, "WIF", wallet_age_days=500)
        eng.record_repay("clean", on_time=True, health_at_repay=1.7)
    for _ in range(5):
        eng.record_open("messy", 20.0, "WIF", wallet_age_days=500)
        eng.record_liquidation("messy")
    assert eng.score("clean") > eng.score("messy")


def test_higher_score_gives_more_ltv_and_cheaper_rate():
    eng = CreditEngine(Config)
    for _ in range(10):
        eng.record_open("pro", 50.0, "WIF", wallet_age_days=700)
        eng.record_repay("pro", on_time=True, health_at_repay=1.8)
    assert eng.ltv_bonus("pro") > eng.ltv_bonus("new")
    assert eng.rate_discount("pro") > eng.rate_discount("new")


def test_ltv_bonus_capped():
    eng = CreditEngine(Config)
    for _ in range(40):
        eng.record_open("max", 100.0, "WIF", wallet_age_days=1000)
        eng.record_repay("max", on_time=True, health_at_repay=2.0)
    assert eng.ltv_bonus("max") <= Config.CREDIT_MAX_LTV_BONUS + 1e-9
    assert eng.rate_discount("max") <= Config.CREDIT_MAX_RATE_DISCOUNT + 1e-9


def test_components_sum_into_score_range():
    eng = CreditEngine(Config)
    eng.record_open("x", 10.0, "WIF", wallet_age_days=100)
    eng.record_repay("x", on_time=True, health_at_repay=1.5)
    comps = eng.components("x")
    assert set(comps) == {"repayment", "activity", "volume", "age", "collateral"}
    assert all(0.0 <= v <= 1.0 for v in comps.values())


def test_tiers_progress():
    eng = CreditEngine(Config)
    profile = CreditProfile(wallet="t", wallet_age_days=900, loans_opened=30,
                            loans_repaid=30, on_time_repayments=30,
                            total_borrowed_sol=600)
    profile.health_samples = 30
    profile.health_sum = 30 * 1.9
    profile.distinct_collateral = {"WIF", "SOL", "AAPLx"}
    _profiles["t"] = profile
    assert eng.tier("t") in {"gold", "platinum"}


def test_on_time_beats_late():
    eng = CreditEngine(Config)
    for _ in range(6):
        eng.record_open("ontime", 20.0, "WIF", wallet_age_days=400)
        eng.record_repay("ontime", on_time=True, health_at_repay=1.6)
        eng.record_open("late", 20.0, "WIF", wallet_age_days=400)
        eng.record_repay("late", on_time=False, health_at_repay=1.6)
    assert eng.score("ontime") > eng.score("late")
