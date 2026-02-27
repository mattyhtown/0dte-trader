# Test Coverage Analysis: 0dte-trader

## Current State

**Test coverage: 0%** — The codebase has zero test files, no testing framework configured, and no coverage tooling.

### Codebase Summary

| File | Lines | Description |
|------|-------|-------------|
| `trading/IBKREvent.py` | 56 | Event class wrapping threading.Event with option data fields |
| `trading/Program.py` | 1954 | Main trading application — IBKR client/wrapper, order logic, CLI |

---

## Testability Analysis

### Tier 1: Pure Functions (Easy to test, high value)

These functions have no side effects and can be tested immediately without mocking:

| Function | Location | What to Test |
|----------|----------|-------------|
| `IBKREvent.compare_delta()` | IBKREvent.py:26 | Delta comparison logic with None, equal, greater, less cases |
| `IBKREvent.check_delta()` | IBKREvent.py:36 | Delta selection from bid/ask/last/model values |
| `IBKREvent.has_complete_data()` | IBKREvent.py:42 | Data completeness checks for OPT, BAG, IND, STK contract types |
| `TradeApp.get_position_diff()` | Program.py:280 | Simple subtraction — trivial but confirms contract |
| `TradeApp.round_price()` | Program.py:293 | Price rounding to tick intervals (edge cases: negative prices, exact multiples) |
| `TradeApp.find_option_by_delta()` | Program.py:680 | Delta search across option chain with bounds filtering |
| `get_wsl_host_ip()` | Program.py:1741 | WSL detection and IP parsing |

### Tier 2: Business Logic (Moderate mocking required)

These contain core trading logic and need IBKR API mocks:

| Function | Location | What to Test |
|----------|----------|-------------|
| `TradeApp.create_order()` | Program.py:758 | Order creation with stop loss and profit taker |
| `TradeApp.create_option_spread_order()` | Program.py:810 | Spread combo contract assembly |
| `TradeApp.create_credit_spread_order()` | Program.py:840 | Credit spread order with leg ratios |
| `TradeApp.execute_limit_order()` | Program.py:336 | Limit order with auto-retry logic |
| `TradeApp.execute_market_order()` | Program.py:308 | Market order with dry-run and zero-quantity guards |
| `TradeApp.register_event() / notify_event() / find_event_by_id()` | Program.py:254-271 | Event registry CRUD operations |
| `TradeApp.get_target_contract()` | Program.py:501 | Contract search fallback logic (IND -> STK) |

### Tier 3: IBKR Callback Handlers (Integration-level)

These are IBKR wrapper callbacks that process incoming data:

| Function | Location | What to Test |
|----------|----------|-------------|
| `TradeApp.tickPrice()` | Program.py:1306 | Bid/ask/last price mapping and auto-cancel |
| `TradeApp.tickOptionComputation()` | Program.py:1569 | Delta extraction by tick type, excess request cancellation |
| `TradeApp.securityDefinitionOptionParameter()` | Program.py:1508 | Option chain parsing, SMART exchange filter, trading class selection |
| `TradeApp.contractDetails()` | Program.py:1610 | Contract details accumulation |
| `TradeApp.orderStatus()` | Program.py:1114 | Order fill detection and event signaling |
| `TradeApp.position()` | Program.py:1200 | Position tracking and rollover detection |
| `TradeApp.error()` | Program.py:1064 | Error handling and event cancellation |

### Tier 4: End-to-End Trading Flows (Hardest to test)

| Function | Location | What to Test |
|----------|----------|-------------|
| `TradeApp.trading_thread()` | Program.py:940 | Full trading flow for all 11 modes |
| `TradeApp.make_daily_trade()` | Program.py:392 | Futures position management and rollover |
| `run() / run_trading_program()` | Program.py:1761-1879 | Application startup and configuration |
| `main()` | Program.py:1881 | CLI argument parsing |

---

## Recommended Test Plan (Priority Order)

### Phase 1: Foundation + Pure Functions

**Goal:** Establish test infrastructure and cover all side-effect-free code.

1. **Set up pytest** with `conftest.py` containing shared fixtures
2. **Test `IBKREvent`** completely:
   - `compare_delta()`: None delta, positive comparison, negative comparison, equal, Decimal vs float inputs
   - `check_delta()`: all None, partial None, all present (3 vs 4 values)
   - `has_complete_data()`: each `secType` branch, missing vs present fields
3. **Test `round_price()`**: exact multiples, non-exact positive/negative values, zero, small decimals
4. **Test `get_position_diff()`**: positive, negative, zero difference
5. **Test `find_option_by_delta()`**: empty chain, single match, closest match, with upper/lower bounds, wrong side filtering
6. **Test `get_wsl_host_ip()`**: mock `uname()` for WSL vs non-WSL, mock file reading

**Estimated coverage gain: ~15-20% of lines**

### Phase 2: Event Management + Order Creation

**Goal:** Test the event registry and order assembly logic with mocked IBKR types.

1. **Test event registry**: `register_event()`, `notify_event()`, `find_event_by_id()` — missing IDs, duplicate registration
2. **Test `create_order()`**: verify order fields, stop loss calculation, profit taker conditional inclusion
3. **Test `create_option_spread_order()`**: verify BAG contract assembly, combo legs
4. **Test `create_credit_spread_order()`**: single and multi-leg shorts/longs, ratio variations
5. **Test `execute_market_order()`**: dry run path, zero quantity path, normal execution path
6. **Test `execute_limit_order()`**: immediate fill, retry with price decrement, stop loss adjustment

**Estimated coverage gain: ~25-30% of lines**

### Phase 3: IBKR Callback Handlers

**Goal:** Verify data flows correctly from IBKR callbacks into internal state.

1. **Test `tickPrice()`**: bid/ask/last mapping, event completion triggering, market data cancellation
2. **Test `tickOptionComputation()`**: delta type mapping, excess request cancellation trigger
3. **Test `securityDefinitionOptionParameter()`**: SMART vs non-SMART exchange filtering, trading class length preference
4. **Test `orderStatus()`**: partial fill vs complete fill, event signaling
5. **Test `position()`**: zero position skip, matching vs non-matching expiry, rollover detection
6. **Test `error()`**: event cancellation on error

**Estimated coverage gain: ~20-25% of lines**

### Phase 4: Trading Mode Integration Tests

**Goal:** Verify each of the 11 trading modes produces correct spread configurations.

1. Test mode 1 (Bull/Bear Put): correct short/long leg delta selection
2. Test mode 2 (Bear/Bull Call): correct short/long leg delta selection
3. Test mode 3 (Iron Condor): four legs correctly assembled
4. Test mode 4 (Butterfly): ITM/ATM/OTM legs with 1:2 ratio
5. Test modes 5-8 (Single options): correct side and direction
6. Test modes 9-10 (Calendar/Diagonal): near/far chain separation
7. Test mode 11 (Covered Call): stock + option combo with 100:1 ratio

**Estimated coverage gain: ~10-15% of lines**

---

## Critical Gaps / Risk Areas

1. **No input validation tests**: Deltas outside [0,1], negative quantities, invalid modes — the code uses `assert` statements that are stripped in optimized Python
2. **No error path testing**: What happens when `search_contracts()` returns empty? When `find_option_by_delta()` returns None?
3. **Threading race conditions**: `request_events` dict is accessed from multiple threads without locks
4. **Retry logic in `execute_limit_order()`**: The infinite retry loop (when `auto_retry_fill_interval > 0`) has no maximum retry count
5. **`cancel_excess_option_request()`** (Program.py:1540): Line 1552 has a likely bug — operator precedence issue with `and` and `<` causing incorrect comparison
6. **`get_daily_trade_contract()`** returns a hardcoded ES futures contract dated `202303` (expired) as default — should be dynamic

---

## Quick Wins

These are the highest-value, lowest-effort tests to write first:

1. `IBKREvent.compare_delta()` — 5 test cases, catches None handling
2. `IBKREvent.has_complete_data()` — 6 test cases, covers all secType branches
3. `TradeApp.round_price()` — 8 test cases, financial rounding correctness is critical
4. `TradeApp.find_option_by_delta()` — 6 test cases, core option selection logic
5. `TradeApp.create_order()` — 4 test cases, verifies order field assembly
