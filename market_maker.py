"""Inventory-skewed market maker running on simulated order flow."""

import matplotlib.pyplot as plt

from bench import make_events
from orderbook.book import OrderBook
from orderbook.order import Order, Side


class MarketMaker:
    """Quotes a bid and an ask around the mid, skewed by inventory."""

    def __init__(self, book: OrderBook, half_spread: int = 2,
                 skew: float = 0.01, size: int = 10) -> None:
        self.book = book
        self.half_spread = half_spread
        self.skew = skew
        self.size = size
        self.inventory = 0
        self.cash = 0
        self._next_id = 10_000_000          # never clashes with event ids
        self._bid: Order | None = None
        self._ask: Order | None = None

    def _settle(self) -> None:
        """Book the fills on our old quotes, then cancel them."""
        for order in (self._bid, self._ask):
            if order is None:
                continue
            # The book mutates this same Order object, so remaining shows
            # our fills. Read it BEFORE cancel, which sets it to 0.
            filled = self.size - order.remaining
            if order.side == Side.BUY:
                self.inventory += filled
                self.cash -= filled * order.price
            else:
                self.inventory -= filled
                self.cash += filled * order.price
            self.book.cancel(order.order_id)
        self._bid = self._ask = None

    def requote(self, timestamp: int) -> None:
        """Replace our quotes around the inventory-skewed mid."""
        self._settle()
        bid, ask = self.book.best_bid(), self.book.best_ask()
        if bid is None or ask is None:
            return
        center = (bid + ask) / 2 - self.skew * self.inventory
        # Clamp so our quotes never cross the book.
        my_bid = min(round(center - self.half_spread), ask - 1)
        my_ask = max(round(center + self.half_spread), bid + 1)
        self._bid = Order(self._next_id, Side.BUY, my_bid, self.size,
                          timestamp)
        self._ask = Order(self._next_id + 1, Side.SELL, my_ask, self.size,
                          timestamp)
        self._next_id += 2
        self.book.submit_limit(self._bid)
        self.book.submit_limit(self._ask)

    def pnl(self, mid: float) -> float:
        """Mark-to-market P&L: cash plus inventory valued at the mid."""
        return self.cash + self.inventory * mid


def run(n: int = 20_000) -> tuple[list[float], list[int]]:
    """Replay n random events with a market maker; return P&L and inventory.

    Note: the mid used to mark P&L includes the market maker's own quotes.
    """
    book = OrderBook()
    mm = MarketMaker(book, half_spread=15, skew=0.01)
    pnls, inventories = [], []
    for i, (kind, payload) in enumerate(make_events(n)):
        if kind == "limit":
            book.submit_limit(payload)
        elif kind == "market":
            book.submit_market(*payload)
        else:
            book.cancel(payload)
        mm.requote(i)
        bid, ask = book.best_bid(), book.best_ask()
        if bid is not None and ask is not None:
            pnls.append(mm.pnl((bid + ask) / 2))
            inventories.append(mm.inventory)
    return pnls, inventories


if __name__ == "__main__":
    pnls, inventories = run()
    print(f"Final P&L: {pnls[-1]:,.0f} ticks, "
          f"final inventory: {inventories[-1]}")
    fig, (ax1, ax2) = plt.subplots(2, 1, sharex=True, figsize=(10, 6))
    ax1.plot(pnls, linewidth=0.8, color="tab:green")
    ax1.set_ylabel("P&L (ticks)")
    ax1.set_title("Market maker")
    ax2.plot(inventories, linewidth=0.8)
    ax2.set_ylabel("Inventory")
    ax2.set_xlabel("Event")
    fig.tight_layout()
    fig.savefig("market_maker.png", dpi=150)
    plt.show()
