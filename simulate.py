"""Replay random order flow and plot the mid-price and spread."""

import matplotlib.pyplot as plt

from bench import make_events
from orderbook.book import OrderBook


def simulate(n: int = 20_000) -> tuple[list[float], list[int]]:
    """Replay n random events; return mid-prices and spreads over time."""
    book = OrderBook()
    mids, spreads = [], []
    for kind, payload in make_events(n):
        if kind == "limit":
            book.submit_limit(payload)
        elif kind == "market":
            book.submit_market(*payload)
        else:
            book.cancel(payload)

        bid, ask = book.best_bid(), book.best_ask()
        if bid is not None and ask is not None:
            mids.append((bid + ask) / 2)
            spreads.append(ask - bid)
    return mids, spreads


def plot(mids: list[float], spreads: list[int]) -> None:
    """Mid-price on top, spread below, sharing the same time axis."""
    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(10, 6))
    ax1.plot(mids, linewidth=0.8)
    ax1.set_ylabel("Mid-price (ticks)")
    ax1.set_title("Simulated order flow")
    ax2.plot(spreads, linewidth=0.8, color="tab:orange")
    ax2.set_ylabel("Spread (ticks)")
    ax2.set_xlabel("Event")
    fig.tight_layout()
    fig.savefig("simulation.png", dpi=150)
    plt.show()


if __name__ == "__main__":
    mids, spreads = simulate()
    print(f"{len(mids)} snapshots, average spread "
          f"{sum(spreads) / len(spreads):.2f} ticks")
    plot(mids, spreads)
