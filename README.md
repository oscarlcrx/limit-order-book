# Limit Order Book

A limit order book and matching engine in pure Python, with price-time
priority, a benchmark, an order-flow simulation and a simple market maker.

## Features
- Limit and market orders, with partial fills
- Price-time priority: best price first, then FIFO at the same price
- Trades execute at the resting order's price
- Cancel by order id in O(1), using lazy deletion
- `best_bid()`, `best_ask()`, `spread()`
- 19 pytest tests covering the edge cases (duplicate ids, invalid input,
  multi-level sweeps, cancels)
- Throughput benchmark and cProfile analysis
- Order-flow simulation and an inventory-skewed market maker with P&L

## Usage
```python
from orderbook.book import OrderBook
from orderbook.order import Order, Side

book = OrderBook()
book.submit_limit(Order(1, Side.BUY, 10010, 30, 1))   # prices in integer ticks
book.submit_limit(Order(2, Side.SELL, 10009, 50, 2))  # trades 30 @ 10010
book.best_ask()                                        # 10009 (20 left resting)
book.cancel(2)                                         # True
```

## Project layout
```
orderbook/order.py    Side, Order, Trade
orderbook/book.py     PriceLevel, OrderBook (matching engine)
tests/test_book.py    pytest suite
bench.py              throughput benchmark + cProfile
simulate.py           random order flow, mid-price and spread charts
market_maker.py       inventory-skewed market maker and P&L
```

## Design
| Structure | Used for | Why |
|---|---|---|
| `heapq` min-heap per side (bids stored as `-price`) | best price | O(1) peek, O(log m) push/pop |
| `dict[price, PriceLevel]` per side | find a level | O(1) lookup |
| `deque` inside each level | time priority | O(1) `append` / `popleft` |
| `dict[order_id, Order]` | cancel by id | O(1) lookup |

Prices are **integer ticks**, never floats, to avoid rounding errors.

**Lazy deletion:** a cancel marks the order dead (`remaining = 0`) instead of
removing it from the middle of its deque, which would be O(n). Dead orders are
skipped when they reach the front of the queue. A level emptied by cancels
stays in the dict until it reaches the top of the heap, where `best_bid()` /
`best_ask()` remove it. This keeps one invariant: a price is in the level dict
if and only if it is in the heap, exactly once, so the heap cannot grow when
orders are cancelled and replaced at the same price.

Orders are validated before anything is matched: a duplicate id or a
non-positive quantity raises `ValueError` and leaves the book unchanged.

## Complexity
m = number of price levels, n = orders at one level.

| Operation | Cost |
|---|---|
| `best_bid` / `best_ask` / `spread` | O(1) amortised |
| Add a resting order | O(1), or O(log m) if it creates a new level |
| Cancel | O(1) |
| Match an order that fills k resting orders across L levels, skipping d cancelled ones | O(k + d + L log m) |
| Market order | O(m) to find the worst opposite price, then as above |

**Trade-off of lazy deletion:** cancels are O(1), but dead orders stay in
their deque until they reach the front (about 16% of deque entries after the
benchmark), and emptied levels stay in memory until they reach the top.

## Performance
`bench.py` replays 200,000 seeded random events (70% limit, 10% market,
20% cancel). Events are generated before the clock starts, so only the book
is timed.

| Version | Events/sec (median of 3 runs) |
|---|---|
| Baseline | ~813k |
| One best-price lookup per matching iteration | ~970k (+19%) |

cProfile showed `_match` as the hotspot. Each iteration called
`best_ask()`/`best_bid()` twice, once to check for a cross and once to get the
price. Merging these cut best-price calls from 372k to 232k.

## Simulation
![Simulated Order Flow](simulation.png)

The mid-price mean-reverts around 10,000, because random orders are placed
around a fixed fair value. The average spread is wide (~20 ticks) because no
participant competes to provide liquidity, which motivates the market maker.

## Market maker
After each event the market maker settles its fills, cancels its quotes and
posts new ones around an inventory-skewed reservation price:

```
center = mid - skew * inventory
bid    = center - half_spread,   ask = center + half_spread
```

Quotes are clamped so they never cross the book. P&L is marked to market:
`cash + inventory * mid`.

![Market Maker P&L and Inventory](market_maker.png)

| half_spread | skew | Final P&L (ticks) |
|---|---|---|
| 2 | 0.01 | ≈ −140k |
| 2 | 0.1 | ≈ −190k |
| **15** | **0.01** | **≈ +260k** |

**Findings:**
- **Adverse selection:** with a tight spread around a noisy mid, the market
  maker gets picked off whenever the mid drifts from fair value. The spread
  must be wider than that noise to be profitable.
- **Skew controls risk, not profitability:** a stronger skew keeps inventory
  smaller, but it gives away more edge on each fill.
- **Caveat:** the order flow has no trend and no informed traders, so these
  profits are much smoother than in a real market.
- **Caveat:** P&L is marked at a mid that includes the market maker's own
  quotes (its quote is the best bid or ask in about 30% of events).

## Running
Requires Python 3.10+.
```
py -m pip install -r requirements.txt
py -m pytest -v
py bench.py
py simulate.py
py market_maker.py
```

## Possible improvements
- O(1) market orders, using a sentinel price instead of `max`/`min` over every level
- Periodic compaction of deques and heaps to free memory from cancelled orders
- A more realistic order flow (drifting fair value, informed traders)