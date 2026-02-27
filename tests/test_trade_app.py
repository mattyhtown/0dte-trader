"""Tests for pure/testable functions in trading.Program.TradeApp."""
import pytest
from unittest.mock import MagicMock, patch, PropertyMock
from decimal import Decimal

# We need to mock the ibapi imports before importing Program
# since ibapi may not be installed in the test environment.
import sys

# Create mock ibapi modules
ibapi_mock = MagicMock()
sys.modules["ibapi"] = ibapi_mock
sys.modules["ibapi.wrapper"] = ibapi_mock.wrapper
sys.modules["ibapi.client"] = ibapi_mock.client
sys.modules["ibapi.utils"] = ibapi_mock.utils
sys.modules["ibapi.common"] = ibapi_mock.common
sys.modules["ibapi.order_condition"] = ibapi_mock.order_condition
sys.modules["ibapi.contract"] = ibapi_mock.contract
sys.modules["ibapi.order"] = ibapi_mock.order
sys.modules["ibapi.order_state"] = ibapi_mock.order_state
sys.modules["ibapi.execution"] = ibapi_mock.execution
sys.modules["ibapi.commission_report"] = ibapi_mock.commission_report
sys.modules["ibapi.ticktype"] = ibapi_mock.ticktype
sys.modules["ibapi.tag_value"] = ibapi_mock.tag_value
sys.modules["ibapi.account_summary_tags"] = ibapi_mock.account_summary_tags
sys.modules["ibapi.scanner"] = ibapi_mock.scanner

# Set up the mock hierarchy so class inheritance works
ibapi_mock.wrapper.EWrapper = type("EWrapper", (), {"__init__": lambda self: None})
ibapi_mock.client.EClient = type("EClient", (), {"__init__": lambda self, wrapper: None})
ibapi_mock.utils.iswrapper = lambda fn: fn

# Provide Object in common module (used by Activity and RequestMgr)
ibapi_mock.common.Object = object

# Mock the wildcard imports
for mod_name in [
    "ibapi.common",
    "ibapi.order_condition",
    "ibapi.contract",
    "ibapi.order",
    "ibapi.order_state",
    "ibapi.ticktype",
    "ibapi.account_summary_tags",
]:
    mod = sys.modules[mod_name]
    # Ensure Contract, Order, ComboLeg, etc. are available
    mod.Contract = MagicMock
    mod.Order = MagicMock
    mod.ComboLeg = MagicMock
    mod.ContractDetails = MagicMock
    mod.OrderId = int
    mod.TickerId = int
    mod.TickType = int
    mod.SetOfString = set
    mod.SetOfFloat = set
    mod.ListOfFamilyCode = list
    mod.ListOfPriceIncrements = list
    mod.ListOfDepthExchanges = list
    mod.SmartComponentMap = list
    mod.HistogramDataList = list
    mod.ListOfHistoricalTick = list
    mod.ListOfHistoricalTickBidAsk = list
    mod.ListOfHistoricalTickLast = list
    mod.BarData = MagicMock
    mod.RealTimeBar = MagicMock
    mod.TickAttrib = MagicMock
    mod.TickAttribLast = MagicMock
    mod.TickAttribBidAsk = MagicMock
    mod.TagValue = MagicMock
    mod.TickTypeEnum = MagicMock()
    mod.TickTypeEnum.BID = 1
    mod.TickTypeEnum.ASK = 2
    mod.COMPETE_AGAINST_BEST_OFFSET_UP_TO_MID = float("inf")
    mod.OrderState = MagicMock

# Provide helpers used by printinstance
ibapi_mock.utils.decimalMaxString = lambda v: str(v)
ibapi_mock.utils.floatMaxString = lambda v: str(v)
ibapi_mock.utils.intMaxString = lambda v: str(v)
ibapi_mock.utils.longMaxString = lambda v: str(v)

# Re-export from common so wildcard imports work at module level
for attr in ["Contract", "Order", "ComboLeg", "ContractDetails", "OrderId",
             "TickerId", "TickType", "SetOfString", "SetOfFloat", "TickTypeEnum",
             "TickAttrib", "TickAttribLast", "TickAttribBidAsk", "BarData",
             "RealTimeBar", "ListOfFamilyCode", "ListOfPriceIncrements",
             "ListOfDepthExchanges", "SmartComponentMap", "HistogramDataList",
             "ListOfHistoricalTick", "ListOfHistoricalTickBidAsk",
             "ListOfHistoricalTickLast", "COMPETE_AGAINST_BEST_OFFSET_UP_TO_MID",
             "OrderState", "TagValue"]:
    val = getattr(ibapi_mock.common, attr, MagicMock())
    setattr(ibapi_mock.common, attr, val)

ibapi_mock.execution.Execution = MagicMock
ibapi_mock.execution.ExecutionFilter = MagicMock
ibapi_mock.commission_report.CommissionReport = MagicMock
ibapi_mock.scanner.ScanData = MagicMock

# Now import the module under test
from trading.Program import TradeApp, get_wsl_host_ip


@pytest.fixture
def trade_app():
    """Create a TradeApp with mocked IBKR internals."""
    app = TradeApp()
    app.nextValidOrderId = 100
    app.option_chain = {}
    app.far_option_chain = {}
    app.round_interval = 0.05
    app.quantity = 1
    app.profit_taking_percentage = 0.0
    return app


class TestRoundPrice:
    def test_exact_multiple_returns_same(self, trade_app):
        assert trade_app.round_price(1.05) == 1.05

    def test_rounds_to_nearest_interval(self, trade_app):
        result = trade_app.round_price(1.07)
        assert result == 1.05 or result == 1.10

    def test_negative_price_preserves_sign(self, trade_app):
        result = trade_app.round_price(-0.775)
        assert result < 0

    def test_zero_price(self, trade_app):
        assert trade_app.round_price(0.0) == 0.0

    def test_exact_multiple_negative(self, trade_app):
        assert trade_app.round_price(-1.10) == -1.10

    def test_rounds_up_when_closer(self, trade_app):
        # 1.08 is closer to 1.10 than 1.05
        result = trade_app.round_price(1.08)
        assert result == 1.10

    def test_rounds_down_when_closer(self, trade_app):
        # 1.06 is closer to 1.05 than 1.10
        result = trade_app.round_price(1.06)
        assert result == 1.05

    def test_different_round_interval(self, trade_app):
        trade_app.round_interval = 0.01
        # Note: round_price uses round(price, 2) first, and round(1.005, 2) == 1.0
        # in Python due to float representation of 1.005 being slightly below 1.005.
        # So 1.005 gets rounded to 1.0 (exact multiple of 0.01), returned as-is.
        assert trade_app.round_price(1.005) == 1.0
        # Unambiguous case:
        assert trade_app.round_price(1.006) == 1.01

    def test_large_interval(self, trade_app):
        trade_app.round_interval = 0.25
        result = trade_app.round_price(1.30)
        assert result == 1.25

    def test_penny_interval(self, trade_app):
        trade_app.round_interval = 0.01
        assert trade_app.round_price(0.555) == 0.56


class TestGetPositionDiff:
    def test_positive_diff(self, trade_app):
        assert trade_app.get_position_diff(5, 10) == 5

    def test_negative_diff(self, trade_app):
        assert trade_app.get_position_diff(10, 5) == -5

    def test_zero_diff(self, trade_app):
        assert trade_app.get_position_diff(5, 5) == 0

    def test_from_zero(self, trade_app):
        assert trade_app.get_position_diff(0, 10) == 10

    def test_to_zero(self, trade_app):
        assert trade_app.get_position_diff(10, 0) == -10


class TestFindOptionByDelta:
    def test_finds_closest_put_delta(self, trade_app, sample_option_chain):
        trade_app.option_chain = sample_option_chain
        result = trade_app.find_option_by_delta(0.16, "P")
        assert result is not None
        assert result["contract"].strike == 4480.0

    def test_finds_closest_call_delta(self, trade_app, sample_option_chain):
        trade_app.option_chain = sample_option_chain
        result = trade_app.find_option_by_delta(0.16, "C")
        assert result is not None
        assert result["contract"].strike == 4520.0

    def test_filters_by_side(self, trade_app, sample_option_chain):
        trade_app.option_chain = sample_option_chain
        result = trade_app.find_option_by_delta(0.16, "P")
        assert result["contract"].right == "P"

    def test_respects_upper_bound(self, trade_app, sample_option_chain):
        trade_app.option_chain = sample_option_chain
        # Upper bound of 0.10 should exclude the 0.16 delta option
        result = trade_app.find_option_by_delta(0.08, "P", delta_upper_bound=Decimal("0.10"))
        assert result is not None
        assert abs(result["delta"]) < Decimal("0.10")

    def test_respects_lower_bound(self, trade_app, sample_option_chain):
        trade_app.option_chain = sample_option_chain
        # Lower bound of 0.10 should exclude the 0.05 delta option
        result = trade_app.find_option_by_delta(0.16, "P", delta_lower_bound=Decimal("0.10"))
        assert result is not None
        assert abs(result["delta"]) > Decimal("0.10")

    def test_empty_chain_returns_none(self, trade_app):
        trade_app.option_chain = {}
        result = trade_app.find_option_by_delta(0.16, "P")
        assert result is None

    def test_no_matching_side_returns_none(self, trade_app):
        trade_app.option_chain = {
            "4500.0P": {
                "bid": 3.0,
                "ask": 3.5,
                "delta": Decimal("-0.10"),
                "contract": MagicMock(strike=4500.0, right="P"),
            }
        }
        result = trade_app.find_option_by_delta(0.10, "C")
        assert result is None

    def test_uses_far_option_chain_when_specified(self, trade_app, sample_option_chain):
        trade_app.far_option_chain = sample_option_chain
        result = trade_app.find_option_by_delta(0.10, "C", is_far=True)
        assert result is not None
        assert result["contract"].strike == 4550.0

    def test_accepts_decimal_delta(self, trade_app, sample_option_chain):
        trade_app.option_chain = sample_option_chain
        result = trade_app.find_option_by_delta(Decimal("0.10"), "P")
        assert result is not None


class TestEventManagement:
    def test_register_event(self, trade_app):
        event = MagicMock()
        event.order_id = 42
        trade_app.register_event(event)
        assert 42 in trade_app.request_events
        assert trade_app.request_events[42] is event

    def test_find_event_by_id_found(self, trade_app):
        event = MagicMock()
        event.order_id = 42
        trade_app.request_events[42] = event
        assert trade_app.find_event_by_id(42) is event

    def test_find_event_by_id_not_found(self, trade_app):
        assert trade_app.find_event_by_id(999) is None

    def test_notify_event_sets_event(self, trade_app):
        event = MagicMock()
        event.order_id = 42
        trade_app.request_events[42] = event
        trade_app.notify_event(42)
        event.set.assert_called_once()

    def test_notify_event_nonexistent_id_no_error(self, trade_app):
        trade_app.notify_event(999)  # Should not raise


class TestNextOrderId:
    def test_increments_order_id(self, trade_app):
        trade_app.nextValidOrderId = 100
        assert trade_app.nextOrderId() == 100
        assert trade_app.nextOrderId() == 101
        assert trade_app.nextOrderId() == 102

    def test_returns_current_then_increments(self, trade_app):
        trade_app.nextValidOrderId = 50
        oid = trade_app.nextOrderId()
        assert oid == 50
        assert trade_app.nextValidOrderId == 51


class TestGetDailyTradeContract:
    def test_returns_set_contract(self, trade_app):
        mock_contract = MagicMock()
        trade_app.contract = mock_contract
        assert trade_app.get_daily_trade_contract() is mock_contract

    def test_returns_default_es_when_none(self, trade_app):
        trade_app.contract = None
        contract = trade_app.get_daily_trade_contract()
        assert contract.symbol == "ES"
        assert contract.secType == "FUT"
        assert contract.exchange == "CME"
        assert contract.currency == "USD"


class TestGetWslHostIp:
    @patch("trading.Program.uname")
    def test_non_wsl_returns_localhost(self, mock_uname):
        mock_uname.return_value = MagicMock(release="5.15.0-generic")
        assert get_wsl_host_ip() == "localhost"

    @patch("builtins.open")
    @patch("trading.Program.uname")
    def test_wsl_reads_resolv_conf(self, mock_uname, mock_open):
        mock_uname.return_value = MagicMock(release="5.15.90.1-microsoft-standard-WSL2")
        mock_open.return_value.__enter__ = lambda s: s
        mock_open.return_value.__exit__ = MagicMock(return_value=False)
        mock_open.return_value.readlines.return_value = [
            "# Generated by WSL\n",
            "nameserver 172.28.0.1\n",
        ]
        result = get_wsl_host_ip()
        assert result == "172.28.0.1"
