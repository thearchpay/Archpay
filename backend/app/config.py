import os


class Config:
    """Central configuration. Values come from the environment with sane defaults
    so the protocol runs end-to-end in dev without any keys (prices are mocked)."""

    # --- Protocol economics ---
    PROTOCOL_FEE_BPS = int(os.getenv("ARCHPAY_FEE_BPS", "75"))          # 0.75% origination fee
    BASE_APR = float(os.getenv("ARCHPAY_BASE_APR", "0.12"))            # 12% base borrow APR
    LIQUIDATION_THRESHOLD = float(os.getenv("ARCHPAY_LIQ_THRESHOLD", "0.85"))  # health < this → liquidatable
    LIQUIDATION_PENALTY = float(os.getenv("ARCHPAY_LIQ_PENALTY", "0.08"))      # 8% penalty on liquidation

    # --- Credit reputation weights (must sum to 1.0) ---
    CREDIT_W_REPAYMENT = float(os.getenv("ARCHPAY_CW_REPAYMENT", "0.40"))
    CREDIT_W_ACTIVITY = float(os.getenv("ARCHPAY_CW_ACTIVITY", "0.15"))
    CREDIT_W_VOLUME = float(os.getenv("ARCHPAY_CW_VOLUME", "0.15"))
    CREDIT_W_AGE = float(os.getenv("ARCHPAY_CW_AGE", "0.15"))
    CREDIT_W_COLLATERAL = float(os.getenv("ARCHPAY_CW_COLLATERAL", "0.15"))

    # Credit score scale and how much it can move terms
    CREDIT_MAX_SCORE = 1000
    CREDIT_MAX_LTV_BONUS = float(os.getenv("ARCHPAY_MAX_LTV_BONUS", "0.10"))   # up to +10% LTV for top credit
    CREDIT_MAX_RATE_DISCOUNT = float(os.getenv("ARCHPAY_MAX_RATE_DISCOUNT", "0.40"))  # up to 40% off APR

    # --- LLM (borrow planner agent) ---
    LLM_PROVIDER = os.getenv("ARCHPAY_LLM_PROVIDER", "anthropic")
    LLM_API_KEY = os.getenv("ARCHPAY_LLM_API_KEY", "")
    LLM_MODEL = os.getenv("ARCHPAY_LLM_MODEL", "claude-haiku-4-5-20251001")
    LLM_BASE_URL = os.getenv("ARCHPAY_LLM_BASE_URL", "https://api.anthropic.com/v1")

    # --- Solana / price oracle ---
    SOLANA_RPC = os.getenv("ARCHPAY_SOLANA_RPC", "https://api.mainnet-beta.solana.com")
    PRICE_API = os.getenv("ARCHPAY_PRICE_API", "https://api.coingecko.com/api/v3")
    PRICE_CACHE_TTL = int(os.getenv("ARCHPAY_PRICE_TTL", "30"))

    HOST = os.getenv("ARCHPAY_HOST", "0.0.0.0")
    PORT = int(os.getenv("ARCHPAY_PORT", "5001"))
    DEBUG = os.getenv("ARCHPAY_DEBUG", "true").lower() == "true"

    @classmethod
    def validate(cls):
        total = (cls.CREDIT_W_REPAYMENT + cls.CREDIT_W_ACTIVITY + cls.CREDIT_W_VOLUME
                 + cls.CREDIT_W_AGE + cls.CREDIT_W_COLLATERAL)
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Credit weights must sum to 1.0, got {total}")
        if not cls.LLM_API_KEY:
            raise ValueError("ARCHPAY_LLM_API_KEY is required for the borrow planner agent")
        return True
