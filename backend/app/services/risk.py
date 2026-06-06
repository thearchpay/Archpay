from ..config import Config


class RiskController:
    """Protocol-level guardrails applied before any loan is opened.
    Keeps single positions and per-asset exposure within safe bounds."""

    # hard caps regardless of credit
    MAX_SINGLE_LOAN_SOL = 5000.0
    MAX_ASSET_SHARE = 0.40   # no single collateral asset > 40% of total borrowed
    # concentration only matters once there's a real book; below this the cap is dormant
    MIN_BOOK_FOR_SHARE_CAP = 200.0

    def __init__(self, config=Config):
        self.config = config

    def check_loan(self, amount_sol: float, collateral_symbol: str,
                   borrowed_by_asset: dict, total_borrowed: float) -> None:
        """Raises ValueError if the loan would breach a guardrail."""
        if amount_sol <= 0:
            raise ValueError("loan amount must be positive")
        if amount_sol > self.MAX_SINGLE_LOAN_SOL:
            raise ValueError(f"loan exceeds max single-loan cap of {self.MAX_SINGLE_LOAN_SOL} SOL")

        projected_total = total_borrowed + amount_sol
        projected_asset = borrowed_by_asset.get(collateral_symbol, 0.0) + amount_sol
        if (projected_total >= self.MIN_BOOK_FOR_SHARE_CAP
                and (projected_asset / projected_total) > self.MAX_ASSET_SHARE):
            raise ValueError(
                f"would push {collateral_symbol} exposure above "
                f"{int(self.MAX_ASSET_SHARE * 100)}% of the book"
            )
