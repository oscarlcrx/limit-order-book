Here’s a first draft of README.md with what’s true today. Sections still to come are marked TODO. Replace the file’s contents with it:

# Limit Order Book

A limit order book and matching engine in pure Python, with price-time priority.

## Features
- Limit orders and market orders, with partial fills
- Price-time priority: best price first, then first-in-first-out at the same price
- Trades execute at the resting order's price
- Cancel by order id (O(1), lazy deletion)
- `best_bid()`, `best_ask()`, `spread()`
- 12 pytest tests covering the edge cases

## Usage
```python
from orderbook.book import OrderBook
from orderbook.order import Order, Side

book = OrderBook()
book.submit_limit(Order(1, Side.BUY, 10010, 30, 1))   # prices in integer ticks
book.submit_limit(Order(2, Side.SELL, 10009, 50, 2))  # trades 30 @ 10010
book.best_ask()                                        # 10009 (20 left resting)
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
removing it from the middle of its deque (O(n)). Dead orders and stale heap
entries are skipped when they reach the front.

## Complexity
m = price levels on a side, k = orders filled

| Operation | Cost |
|---|---|
| Add to existing level | O(1) |
| Add, new level | O(log m) |
| Cancel | O(1) |
| Best bid / ask | O(1) amortised |
| Match | O(k + levels emptied × log m) |

## Performance
200,000 seeded random events (70% limit, 10% market, 20% cancel), Python 3.15, Windows:
**~355,000 events/sec** (baseline). `py bench.py` reproduces it.

*TODO: optimisations and before/after numbers.*

## Tests
```
py -m pip install pytest
py -m pytest -v
```

*TODO: simulation, charts, market maker.*