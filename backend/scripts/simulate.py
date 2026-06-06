"""End-to-end Archpay walkthrough with mocked prices (no network/keys).

Shows: lenders fund the vault, a fresh wallet borrows at base terms, repays,
builds credit over several loans, and ends up with better LTV + a cheaper rate.
Then a position goes underwater and gets liquidated.
"""
import sys, os
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.config import Config
from app.services.solana_client import SolanaClient
from app.services.collateral import CollateralRegistry
from app.services.credit import CreditEngine, _profiles
from app.services.vault import VaultEngine, _vault
from app.services.risk import RiskController
from app.services.liquidation import LiquidationEngine
from app.services.loan_engine import LoanEngine, _loans


def make_engine(sol_price=150.0, wif_price=2.40):
    sol = MagicMock(spec=SolanaClient)
    prices = {"SOL": sol_price, "WIF": wif_price, "JUP": 0.85, "AAPLx": 220.0}
    sol.sol_price_usd.return_value = sol_price
    sol.asset_price_usd.side_effect = lambda s: prices.get(s, 1.0)
    eng = LoanEngine(sol, CollateralRegistry(), CreditEngine(Config),
                     VaultEngine(Config), RiskController(Config),
                     LiquidationEngine(Config), Config)
    return eng, sol


def main():
    _profiles.clear(); _loans.clear()
    _vault.total_deposited_sol = 0.0; _vault.total_borrowed_sol = 0.0
    _vault.interest_accrued_sol = 0.0; _vault.lenders = {}

    eng, sol = make_engine()
    print("Archpay Simulation")
    print("=" * 56)

    # lenders fund the pool
    eng.vault.deposit("lenderA", 1000.0)
    eng.vault.deposit("lenderB", 500.0)
    print(f"\nVault funded: {eng.vault.vault.available_sol:.0f} SOL available "
          f"(util {eng.vault.vault.utilization:.0%})")

    alice = "AL1ce"
    print(f"\nFresh wallet {alice}:")
    print(f"  score={eng.credit.score(alice)} tier={eng.credit.tier(alice)}")
    q0 = eng.quote(alice, "WIF", 10000)
    print(f"  quote on 10,000 WIF → LTV {q0.effective_ltv:.0%}, "
          f"max {q0.max_borrow_sol:.2f} SOL @ {q0.apr:.2%} APR")

    # build credit: open + repay several healthy loans
    for i in range(6):
        ln = eng.open(alice, "WIF", 10000, q0.max_borrow_sol * 0.6, wallet_age_days=400)
        eng.accrue_interest(ln, hours=240)
        eng.repay(ln.id, on_time=True)

    print(f"\nAfter 6 clean repayments:")
    print(f"  score={eng.credit.score(alice)} tier={eng.credit.tier(alice)}")
    comp = eng.credit.components(alice)
    print(f"  components: " + ", ".join(f"{k}={v:.2f}" for k, v in comp.items()))
    q1 = eng.quote(alice, "WIF", 10000)
    print(f"  new quote → LTV {q1.effective_ltv:.0%} (was {q0.effective_ltv:.0%}), "
          f"max {q1.max_borrow_sol:.2f} SOL @ {q1.apr:.2%} APR (was {q0.apr:.2%})")

    # liquidation path: open near max, price of collateral craters
    print(f"\nLiquidation scenario:")
    bob = "B0b"
    ln = eng.open(bob, "WIF", 5000, eng.quote(bob, "WIF", 5000).max_borrow_sol, wallet_age_days=30)
    print(f"  {bob} borrowed {ln.principal_sol:.2f} SOL, health="
          f"{eng.current_health(ln):.2f}")
    sol.asset_price_usd.side_effect = lambda s: {"WIF": 0.95, "SOL": 150.0}.get(s, 1.0)
    print(f"  WIF crashes 2.40 → 0.95, health={eng.current_health(ln):.2f}")
    res = eng.liquidate(ln.id)
    print(f"  liquidated: seized ${res['seized_usd']:.2f}, "
          f"{bob} score now {eng.credit.score(bob)}")

    print("\n" + "=" * 56)
    print("Borrow against what you hold; repay to build credit; "
          "better credit = better terms. That's Archpay.")


if __name__ == "__main__":
    main()
