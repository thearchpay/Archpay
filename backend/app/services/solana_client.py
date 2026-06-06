import httpx
from ..config import Config
from ..utils import get_logger, TTLCache, retry

log = get_logger("solana")

# Approved collateral assets mapped to CoinGecko ids for live pricing.
# Fallback prices keep dev/tests deterministic with no network.
_COINGECKO_IDS = {
    "SOL": "solana",
    "JUP": "jupiter-exchange-solana",
    "WIF": "dogwifcoin",
    "BONK": "bonk",
}

_FALLBACK_USD = {
    "SOL": 150.0,
    "JUP": 0.85,
    "WIF": 2.40,
    "BONK": 0.000022,
    # Tokenized stocks (xStocks-style) — fallback marks
    "AAPLx": 220.0,
    "TSLAx": 250.0,
    "NVDAx": 120.0,
}


class SolanaClient:
    """Price oracle for SOL and approved collateral assets."""

    def __init__(self, config=Config):
        self.config = config
        self._cache = TTLCache(ttl=config.PRICE_CACHE_TTL)

    def sol_price_usd(self) -> float:
        return self.asset_price_usd("SOL")

    def asset_price_usd(self, symbol: str) -> float:
        symbol = symbol.upper() if symbol.upper() in _FALLBACK_USD else symbol
        cached = self._cache.get(f"px:{symbol}")
        if cached is not None:
            return cached
        price = self._fetch(symbol)
        self._cache.set(f"px:{symbol}", price)
        return price

    @retry(times=2, delay=0.3, exceptions=(httpx.HTTPError,))
    def _fetch(self, symbol: str) -> float:
        cg_id = _COINGECKO_IDS.get(symbol)
        if cg_id:
            try:
                url = f"{self.config.PRICE_API}/simple/price"
                r = httpx.get(url, params={"ids": cg_id, "vs_currencies": "usd"}, timeout=5.0)
                r.raise_for_status()
                return float(r.json()[cg_id]["usd"])
            except Exception as e:  # noqa: BLE001
                log.warning("price fetch failed for %s, using fallback: %s", symbol, e)
        return _FALLBACK_USD.get(symbol, 0.0)
