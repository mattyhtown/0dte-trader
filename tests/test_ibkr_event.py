"""Tests for trading.IBKREvent."""
import pytest
from unittest.mock import MagicMock
from decimal import Decimal
from trading.IBKREvent import IBKREvent


class TestIBKREventInit:
    def test_default_fields(self, ibkr_event):
        assert ibkr_event.order_id == 1
        assert ibkr_event.contract is None
        assert ibkr_event.target_expiration is None
        assert ibkr_event.option_strikes is None
        assert ibkr_event.option_expirations is None
        assert ibkr_event.option_trading_class is None
        assert ibkr_event.option_bid is None
        assert ibkr_event.option_ask is None
        assert ibkr_event.option_delta is None
        assert ibkr_event.option_delta_bid is None
        assert ibkr_event.option_delta_ask is None
        assert ibkr_event.option_delta_last is None
        assert ibkr_event.option_delta_model is None
        assert ibkr_event.option_req_cancelled is False
        assert ibkr_event.get_prices is True
        assert ibkr_event.last is None

    def test_with_contract(self, ibkr_event_with_contract):
        assert ibkr_event_with_contract.contract is not None
        assert ibkr_event_with_contract.contract.secType == "OPT"

    def test_inherits_threading_event(self, ibkr_event):
        assert not ibkr_event.is_set()
        ibkr_event.set()
        assert ibkr_event.is_set()
        ibkr_event.clear()
        assert not ibkr_event.is_set()


class TestCompareDelta:
    def test_returns_none_when_delta_is_none(self, ibkr_event):
        assert ibkr_event.option_delta is None
        assert ibkr_event.compare_delta(0.5) is None

    def test_returns_1_when_input_greater_than_current(self, ibkr_event):
        ibkr_event.option_delta = Decimal("0.10")
        assert ibkr_event.compare_delta(0.20) == 1

    def test_returns_negative_1_when_input_less_than_current(self, ibkr_event):
        ibkr_event.option_delta = Decimal("0.20")
        assert ibkr_event.compare_delta(0.10) == -1

    def test_returns_0_when_equal_with_decimal(self, ibkr_event):
        """Equality works correctly when passing a Decimal."""
        ibkr_event.option_delta = Decimal("0.15")
        assert ibkr_event.compare_delta(Decimal("0.15")) == 0

    def test_float_equality_has_precision_issue(self, ibkr_event):
        """BUG: Passing float 0.15 to compare_delta doesn't equal Decimal('0.15')
        because Decimal(0.15) creates Decimal('0.14999999...') due to float representation.
        This is a known precision issue — callers should use Decimal strings."""
        ibkr_event.option_delta = Decimal("0.15")
        # This returns -1 instead of 0 due to float->Decimal conversion
        assert ibkr_event.compare_delta(0.15) == -1

    def test_uses_absolute_value_of_current_delta(self, ibkr_event):
        ibkr_event.option_delta = Decimal("-0.20")
        # abs(-0.20) = 0.20, compared with 0.10 → input < current → -1
        assert ibkr_event.compare_delta(0.10) == -1

    def test_accepts_decimal_input(self, ibkr_event):
        ibkr_event.option_delta = Decimal("0.10")
        assert ibkr_event.compare_delta(Decimal("0.20")) == 1

    def test_accepts_float_input(self, ibkr_event):
        ibkr_event.option_delta = Decimal("0.10")
        assert ibkr_event.compare_delta(0.20) == 1


class TestCheckDelta:
    def test_all_four_deltas_present_takes_max(self, ibkr_event):
        ibkr_event.option_delta_bid = Decimal("0.10")
        ibkr_event.option_delta_ask = Decimal("0.12")
        ibkr_event.option_delta_last = Decimal("0.15")
        ibkr_event.option_delta_model = Decimal("0.11")
        ibkr_event.check_delta()
        assert ibkr_event.option_delta == Decimal("0.15")

    def test_three_deltas_no_last_takes_max_of_three(self, ibkr_event):
        ibkr_event.option_delta_bid = Decimal("0.10")
        ibkr_event.option_delta_ask = Decimal("0.12")
        ibkr_event.option_delta_last = None
        ibkr_event.option_delta_model = Decimal("0.14")
        ibkr_event.check_delta()
        assert ibkr_event.option_delta == Decimal("0.14")

    def test_only_bid_and_ask_no_update(self, ibkr_event):
        ibkr_event.option_delta_bid = Decimal("0.10")
        ibkr_event.option_delta_ask = Decimal("0.12")
        ibkr_event.check_delta()
        assert ibkr_event.option_delta is None

    def test_all_none_no_update(self, ibkr_event):
        ibkr_event.check_delta()
        assert ibkr_event.option_delta is None

    def test_negative_deltas_for_puts(self, ibkr_event):
        ibkr_event.option_delta_bid = Decimal("-0.10")
        ibkr_event.option_delta_ask = Decimal("-0.08")
        ibkr_event.option_delta_last = Decimal("-0.05")
        ibkr_event.option_delta_model = Decimal("-0.09")
        ibkr_event.check_delta()
        # max of negatives: -0.05 is the "max"
        assert ibkr_event.option_delta == Decimal("-0.05")


class TestHasCompleteData:
    def test_opt_contract_complete(self, ibkr_event_with_contract):
        e = ibkr_event_with_contract
        e.option_bid = 1.50
        e.option_ask = 2.00
        e.option_delta = Decimal("0.15")
        assert e.has_complete_data() is True

    def test_opt_contract_missing_delta(self, ibkr_event_with_contract):
        e = ibkr_event_with_contract
        e.option_bid = 1.50
        e.option_ask = 2.00
        assert e.has_complete_data() is False

    def test_opt_contract_missing_bid(self, ibkr_event_with_contract):
        e = ibkr_event_with_contract
        e.option_ask = 2.00
        e.option_delta = Decimal("0.15")
        assert e.has_complete_data() is False

    def test_opt_contract_no_prices_needed(self, ibkr_event_with_contract):
        e = ibkr_event_with_contract
        e.get_prices = False
        e.option_delta = Decimal("0.15")
        assert e.has_complete_data() is True

    def test_bag_contract_no_delta_needed(self):
        contract = MagicMock()
        contract.secType = "BAG"
        e = IBKREvent(order_id=1, contract=contract)
        e.option_bid = 1.0
        e.option_ask = 1.5
        assert e.has_complete_data() is True

    def test_bag_contract_missing_prices(self):
        contract = MagicMock()
        contract.secType = "BAG"
        e = IBKREvent(order_id=1, contract=contract)
        assert e.has_complete_data() is False

    def test_ind_contract_needs_last(self):
        contract = MagicMock()
        contract.secType = "IND"
        e = IBKREvent(order_id=1, contract=contract)
        assert e.has_complete_data() is False
        e.last = 4500.0
        assert e.has_complete_data() is True

    def test_stk_contract_needs_last(self):
        contract = MagicMock()
        contract.secType = "STK"
        e = IBKREvent(order_id=1, contract=contract)
        assert e.has_complete_data() is False
        e.last = 150.0
        assert e.has_complete_data() is True

    def test_no_contract_returns_true(self, ibkr_event):
        assert ibkr_event.has_complete_data() is True
