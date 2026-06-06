"""Shared service singletons wired together once and reused across requests."""
from ..config import Config
from .solana_client import SolanaClient
from .collateral import CollateralRegistry
from .credit import CreditEngine
from .vault import VaultEngine
from .risk import RiskController
from .liquidation import LiquidationEngine
from .loan_engine import LoanEngine
from .planner import BorrowPlanner

solana = SolanaClient(Config)
collateral = CollateralRegistry()
credit = CreditEngine(Config)
vault = VaultEngine(Config)
risk = RiskController(Config)
liquidation = LiquidationEngine(Config)
loans = LoanEngine(solana, collateral, credit, vault, risk, liquidation, Config)
planner = BorrowPlanner(loans, credit, Config)
