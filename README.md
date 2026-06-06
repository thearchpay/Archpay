<img width="1600" height="907" alt="WhatsApp Image 2026-06-07 at 01 28 59" src="https://github.com/user-attachments/assets/e4ab021b-c50b-446a-8e5e-722947cc0370" />

**A Solana-native credit and liquidity protocol.** Unlock SOL from the assets you already hold —
memecoins, tokenized stocks, and other approved Solana tokens — without selling your position. Every
loan you repay builds a wallet-based credit reputation that earns you better terms over time.

---

## Why Archpay

Selling to raise cash means giving up your upside. Archpay lets you keep market exposure and still get
liquid: pledge approved collateral, draw SOL in seconds, and pay it back on your schedule. Unlike a
flat one-size-fits-all money market, Archpay reads how a wallet actually behaves and prices risk
accordingly — borrowers with a clean history get higher LTV and a cheaper rate.

## How it works

```
        collateral (WIF / AAPLx / SOL …)
                    │
                    ▼
   ┌──────────────────────────────────┐
   │  oracle   → value the collateral  │
   │  credit   → score the wallet      │  ← repayment, activity, volume, age, behavior
   │  LTV      → base × (1 + bonus)     │
   │  risk     → guardrails + caps      │
   └──────────────────────────────────┘
                    │ draws from
                    ▼
            lending vault (SOL)  ──►  borrower receives SOL
                    ▲
        repay (principal + interest) ──► credit score improves
        or health < 1 ──► liquidation ──► credit score drops
```

## Wallet credit reputation (the core)

A wallet's score (0–1000) is a weighted blend of five signals — derived live from raw on-chain
behavior, never stored as a frozen number:

| Signal | Weight | What it captures |
|---|---|---|
| Repayment history | 40% | repaid vs liquidated, on-time vs late |
| Loan activity | 15% | how many loans (log curve, diminishing returns) |
| Borrowing volume | 15% | total SOL borrowed (log-scaled) |
| Wallet age | 15% | how long the wallet has existed |
| Collateral behavior | 15% | avg health maintained + collateral diversity |

Score → tier → terms:

| Tier | Score | Effect |
|---|---|---|
| Bronze | < 450 | base terms |
| Silver | 450–649 | small LTV/rate improvement |
| Gold | 650–799 | meaningful improvement |
| Platinum | 800+ | up to +10% LTV and up to 40% off the borrow APR |

## Approved collateral

Memecoins are volatile → lower LTV; tokenized stocks and bluechips are steadier → higher LTV.

| Asset | Kind | Base LTV | Risk |
|---|---|---|---|
| SOL | bluechip | 70% | low |
| JUP | bluechip | 55% | medium |
| AAPLx / NVDAx / TSLAx | tokenized stock | 60–65% | low–medium |
| WIF | memecoin | 35% | high |
| BONK | memecoin | 30% | high |

## Risk & liquidation

- **Health factor** = `collateral_value × liquidation_threshold / debt_value`. Below `1.0` a loan is
  liquidatable.
- **Penalty + asset bonus** reward liquidators and protect the pool.
- **Guardrails**: max single-loan cap and a per-asset concentration cap that activates once the book
  is large enough to matter.

## Vaults

Lenders deposit SOL into a shared vault and earn interest from real borrow demand. The variable rate
scales with utilization, so lenders are paid more exactly when capital is in demand.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/market` | rates, threshold, vault snapshot, SOL price |
| GET | `/api/collateral` | approved assets + live prices |
| GET | `/api/credit/<wallet>` | full credit profile + components |
| POST | `/api/credit/simulate` | preview a hypothetical profile's score |
| POST | `/api/loan/quote` | LTV, max borrow, APR, fee for a position |
| POST | `/api/loan/open` | open a loan, draw SOL |
| POST | `/api/loan/plan` | NL request → priced loan (LLM agent) |
| POST | `/api/loan/<id>/repay` | repay; builds credit |
| POST | `/api/loan/<id>/liquidate` | liquidate an underwater loan |
| GET | `/api/loan/list?wallet=` | list loans |
| POST | `/api/vault/deposit` · `/withdraw` | lender liquidity |

## Run it

```bash
# backend
cd backend
pip install -r requirements.txt
python run.py            # :5001

# frontend
cd frontend
npm install
npm run dev              # :3000

# tests (no API keys / network needed — prices are mocked)
pytest tests/ -v

# end-to-end walkthrough
python backend/scripts/simulate.py
```

Configuration is environment-driven; copy `.env.example` to `.env`. The borrow planner agent needs
`ARCHPAY_LLM_API_KEY`; everything else runs without it.

## License

MIT — see [LICENSE](LICENSE).
