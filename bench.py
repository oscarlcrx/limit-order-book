"""Throughput benchmark and cProfile analysis of the order book."""

import cProfile
import pstats
import random
import time

from orderbook.book import OrderBook
from orderbook.order import Order, Side

N = 200_000
MID = 10_000


def make_events(n: int, seed: int = 42) -> list[tuple[str, object]]:
    """Random mix: 70% limit, 10% market, 20% cancel."""
    rng = random.Random(seed)
    events = []
    for i in range(1, n + 1):
        side = Side.BUY if rng.random() < 0.5 else Side.SELL
        qty = rng.randint(1, 100)
        r = rng.random()
        if r < 0.7:
            price = MID + rng.randint(-50, 50)
            events.append(("limit", Order(i, side, price, qty, i)))
        elif r < 0.8:
            events.append(("market", (i, side, qty, i)))
        else:
            events.append(("cancel", rng.randint(1, i)))
    return events


def run(events: list) -> None:
    """Feed every event to a fresh book."""
    book = OrderBook()
    for kind, payload in events:
        if kind == "limit":
            book.submit_limit(payload)
        elif kind == "market":
            book.submit_market(*payload)
        else:
            book.cancel(payload)


if __name__ == "__main__":
    # 1. Timing: build the events first, then time only run().
    events = make_events(N)
    start = time.perf_counter()
    run(events)
    elapsed = time.perf_counter() - start
    print(f"{N:,} events in {elapsed:.2f}s -> {N / elapsed:,.0f} events/sec")

    # 2. Profiling: fresh events, because run() mutated the old orders.
    events = make_events(N)
    profiler = cProfile.Profile()
    profiler.enable()
    run(events)
    profiler.disable()
    pstats.Stats(profiler).sort_stats("tottime").print_stats(10)
