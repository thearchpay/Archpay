# Contributing to Archpay

PRs welcome.

## Setup
```bash
git clone https://github.com/archpaydev/archpay.git
cd archpay && cp .env.example .env
npm run setup
```

## Tests
```bash
pytest tests/ -v
```
Fully unit-tested with no API keys or network (prices are mocked). The credit engine, loan lifecycle,
vault, collateral whitelist, risk controls, and liquidation logic are all covered.

## Branches
`feature/`, `hotfix/`, `chore/`

## Commits
Conventional: `feat:`, `fix:`, `chore:`, `docs:`

## Roadmap
- On-chain settlement + vault program (Anchor)
- Real wallet-age and history ingestion from chain data (replacing supplied signals)
- Multi-collateral positions and cross-margining
- Keeper network for liquidations
- Pyth/Switchboard price feeds in place of the REST oracle
- Isolated vs shared vault markets per risk tier

## Note on git
Commits are authored anonymously as the project — no personal contributor identity.
