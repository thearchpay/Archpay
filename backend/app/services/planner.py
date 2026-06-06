import json
import httpx
from ..config import Config
from ..utils import get_logger

log = get_logger("planner")

_SYSTEM = """You are Archpay's borrow planner. Convert a user's plain-language request
into a single JSON object describing the loan they want. Respond with ONLY JSON, no prose.

Schema:
{
  "collateral_symbol": "<one of the approved symbols>",
  "collateral_amount": <number>,
  "intent": "<short restatement of what the user wants>"
}

Approved collateral symbols: SOL, JUP, WIF, BONK, AAPLx, TSLAx, NVDAx.
If the user names an asset not on the list, pick the closest approved one.
"""


class BorrowPlanner:
    """LLM agent that turns natural language into a structured loan request,
    then prices it through the loan engine."""

    def __init__(self, loan_engine, credit, config=Config):
        self.loans = loan_engine
        self.credit = credit
        self.config = config

    def plan(self, wallet: str, message: str) -> dict:
        spec = self._llm_spec(message)
        quote = self.loans.quote(wallet, spec["collateral_symbol"], spec["collateral_amount"])
        return {"request": spec, "quote": quote.to_dict()}

    def _llm_spec(self, message: str) -> dict:
        if not self.config.LLM_API_KEY:
            raise ValueError("ARCHPAY_LLM_API_KEY not configured")
        if self.config.LLM_PROVIDER == "anthropic":
            return self._anthropic(message)
        return self._openai_compatible(message)

    def _anthropic(self, message: str) -> dict:
        r = httpx.post(
            f"{self.config.LLM_BASE_URL}/messages",
            headers={
                "x-api-key": self.config.LLM_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.config.LLM_MODEL,
                "max_tokens": 400,
                "system": _SYSTEM,
                "messages": [{"role": "user", "content": message}],
            },
            timeout=30.0,
        )
        r.raise_for_status()
        text = r.json()["content"][0]["text"]
        return self._parse(text)

    def _openai_compatible(self, message: str) -> dict:
        r = httpx.post(
            f"{self.config.LLM_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {self.config.LLM_API_KEY}"},
            json={
                "model": self.config.LLM_MODEL,
                "max_tokens": 400,
                "messages": [
                    {"role": "system", "content": _SYSTEM},
                    {"role": "user", "content": message},
                ],
            },
            timeout=30.0,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"]
        return self._parse(text)

    def _parse(self, text: str) -> dict:
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```")[1].lstrip("json").strip()
        spec = json.loads(text)
        spec["collateral_amount"] = float(spec["collateral_amount"])
        return spec
