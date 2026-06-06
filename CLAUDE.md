# Archpay

## Overview
A **Solana-native credit and liquidity protocol**. Borrowers pledge approved assets (memecoins,
tokenized stocks, bluechips) as collateral and draw **SOL** without selling. Every repaid loan builds
a **wallet credit reputation** that unlocks higher LTV and a lower borrow rate.

## Stack
- **Backend**: Python 3.11, Flask 3.0, httpx
- **Frontend**: Vue 3 + Vite
- **AI**: Anthropic Claude (primary), DeepInfra/OpenAI-compatible (fallback)

## Structure
```
backend/app/services/
  solana_client.py  — price oracle for SOL + approved assets (CoinGecko + fallback)
  collateral.py     — approved-asset whitelist, base LTV + risk tier
  credit.py         — wallet credit reputation: 5 weighted signals → score/tier/terms [core]
  vault.py          — shared lending pool, utilization-based variable rate
  risk.py           — guardrails: max loan, per-asset concentration cap
  liquidation.py    — health factor, liquidatable check, seize amount
  loan_engine.py    — quote → open → repay / liquidate, ties everything together [core]
  planner.py        — borrow agent: NL request → structured loan + quote (LLM)
  registry.py       — shared singletons
```

## Credit score (the differentiator)
`score = 1000 × Σ weight_i · component_i`, components each normalized to 0..1:
- repayment (0.40): repaid/closed ratio, on-time ratio, liquidation penalty
- activity (0.15): log1p(loans) / log1p(ref)
- volume (0.15): log1p(borrowed) / log1p(ref)
- age (0.15): days / ref
- collateral (0.15): avg health / ref + collateral diversity

Score → LTV bonus (≤ +10%) and rate discount (≤ 40% off APR). Tiers: bronze/silver/gold/platinum.
Profiles store **raw signals** only; the score is always derived so the formula can change freely.

## Loan flow
quote (value × effective_LTV → max borrow, APR, fee) → open (risk check, draw from vault, record
credit) → repay (settle vault, grow pool with interest, build credit) OR liquidate (health < 1, seize
collateral + penalty, hit credit).

## API
`/api/market` · `/api/collateral` · `/api/credit/<wallet>` · `/api/credit/simulate` ·
`/api/loan/quote|open|plan` · `/api/loan/<id>/repay|liquidate` · `/api/loan/list` ·
`/api/vault/deposit|withdraw`

## Dev
```bash
npm run dev                       # both servers
pytest tests/ -v                  # no API keys (prices mocked)
python backend/scripts/simulate.py  # fund vault, borrow, build credit, liquidate
```
Tests cover the credit engine (components/tiers/term adjustments), the loan lifecycle (quote/open/
repay/liquidate + credit feedback), and vault/collateral/risk/liquidation primitives.

## Note on git
Commits authored anonymously as the project (no personal contributor).
