"""Shared fixtures for 0dte-trader tests."""
import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal
from trading.IBKREvent import IBKREvent


@pytest.fixture
def ibkr_event():
    """Create a basic IBKREvent with order_id=1."""
    return IBKREvent(order_id=1)


@pytest.fixture
def ibkr_event_with_contract():
    """Create an IBKREvent with a mock OPT contract."""
    contract = MagicMock()
    contract.secType = "OPT"
    contract.strike = 4500.0
    contract.right = "P"
    contract.symbol = "SPX"
    return IBKREvent(order_id=1, contract=contract)


@pytest.fixture
def sample_option_chain():
    """A sample option chain dict matching the format used in TradeApp."""
    return {
        "4400.0P": {
            "bid": 1.50,
            "ask": 2.00,
            "delta": Decimal("-0.05"),
            "contract": MagicMock(strike=4400.0, right="P"),
        },
        "4450.0P": {
            "bid": 3.00,
            "ask": 3.50,
            "delta": Decimal("-0.10"),
            "contract": MagicMock(strike=4450.0, right="P"),
        },
        "4480.0P": {
            "bid": 5.00,
            "ask": 5.80,
            "delta": Decimal("-0.16"),
            "contract": MagicMock(strike=4480.0, right="P"),
        },
        "4520.0C": {
            "bid": 4.00,
            "ask": 4.60,
            "delta": Decimal("0.16"),
            "contract": MagicMock(strike=4520.0, right="C"),
        },
        "4550.0C": {
            "bid": 2.50,
            "ask": 3.00,
            "delta": Decimal("0.10"),
            "contract": MagicMock(strike=4550.0, right="C"),
        },
        "4600.0C": {
            "bid": 0.80,
            "ask": 1.20,
            "delta": Decimal("0.05"),
            "contract": MagicMock(strike=4600.0, right="C"),
        },
    }
