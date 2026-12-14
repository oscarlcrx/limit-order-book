"""Unit tests for the order book."""

import pytest

from orderbook.book import OrderBook
from orderbook.order import Order, Side, Trade


@pytest.fixture
def book():
    """Bids 10010x30 and 10008x70, ask 10012x20."""
    b = OrderBook()
    b.add_order(Order(1, Side.BUY, 10010, 30, 1))
    b.add_order(Order(2, Side.BUY, 10008, 70, 2))
    b.add_order(Order(3, Side.SELL, 10012, 20, 3))
    return b


# --- Best prices -----------------------------------------------------------

def test_best_prices_and_spread(book):
    assert book.best_bid() == 10010
    assert book.best_ask() == 10012
    assert book.spread() == 2


def test_empty_book_returns_none():
    empty = OrderBook()
    assert empty.best_bid() is None
    assert empty.best_ask() is None
    assert empty.spread() is None


def test_duplicate_id_rejected(book):
    with pytest.raises(ValueError):
        book.add_order(Order(1, Side.BUY, 10000, 5, 4))


# --- Limit orders ----------------------------------------------------------

def test_non_crossing_limit_rests(book):
    assert book.submit_limit(Order(10, Side.BUY, 10011, 5, 10)) == []
    assert book.best_bid() == 10011


def test_trade_at_resting_price(book):
    trades = book.submit_limit(Order(8, Side.BUY, 10015, 5, 8))
    assert trades == [Trade(8, 3, 10012, 5, 8)]


def test_partial_fill_rests_remainder(book):
    trades = book.submit_limit(Order(7, Side.SELL, 10009, 50, 7))
    assert trades == [Trade(1, 7, 10010, 30, 7)]
    assert book.best_bid() == 10008
    assert book.best_ask() == 10009       # the leftover 20 rests
    assert book.cancel(1) is False        # filled order is gone


def test_time_priority_at_same_price(book):
    book.add_order(Order(4, Side.BUY, 10010, 10, 4))   # behind order 1
    trades = book.submit_market(5, Side.SELL, 35, 5)
    assert [t.buy_order_id for t in trades] == [1, 4]
    assert [t.quantity for t in trades] == [30, 5]


# --- Market orders ---------------------------------------------------------

def test_market_sweeps_levels_and_drops_leftover(book):
    trades = book.submit_market(9, Side.SELL, 200, 9)
    assert [(t.price, t.quantity) for t in trades] == [(10010, 30),
                                                       (10008, 70)]
    assert book.best_bid() is None


def test_market_on_empty_side():
    assert OrderBook().submit_market(1, Side.BUY, 10, 1) == []


# --- Cancel ----------------------------------------------------------------

def test_cancel_unknown_id(book):
    assert book.cancel(99) is False


def test_cancel_removes_level(book):
    assert book.cancel(1) is True
    assert book.best_bid() == 10008
    assert book.cancel(1) is False        # second cancel fails


def test_cancelled_order_is_skipped(book):
    book.cancel(1)                        # make 10008 the best bid
    book.add_order(Order(4, Side.BUY, 10008, 10, 4))
    book.cancel(2)                        # dead order at the front
    trades = book.submit_market(9, Side.SELL, 5, 9)
    assert trades[0].buy_order_id == 4


# --- Validation and lazy deletion ----------------------------------------

def test_duplicate_id_rejected_before_matching(book):
    with pytest.raises(ValueError):
        book.submit_limit(Order(3, Side.BUY, 10012, 5, 4))  # 3 is resting
    assert book.best_ask() == 10012                        # nothing traded


def test_market_order_duplicate_id_rejected(book):
    with pytest.raises(ValueError):
        book.submit_market(1, Side.SELL, 5, 4)


def test_invalid_quantity_rejected():
    with pytest.raises(ValueError):
        Order(1, Side.BUY, 10000, 0, 1)
    with pytest.raises(ValueError):
        OrderBook().submit_market(1, Side.BUY, -5, 1)


def test_limit_buy_sweeps_several_levels(book):
    book.add_order(Order(4, Side.SELL, 10013, 10, 4))
    trades = book.submit_limit(Order(5, Side.BUY, 10013, 25, 5))
    assert trades == [Trade(5, 3, 10012, 20, 5), Trade(5, 4, 10013, 5, 5)]
    assert book.best_ask() == 10013                  # 5 left of order 4


def test_cancel_then_reuse_same_price(book):
    book.cancel(3)                                   # ask level emptied
    book.add_order(Order(4, Side.SELL, 10012, 7, 4))
    trades = book.submit_market(5, Side.BUY, 10, 5)
    assert trades == [Trade(5, 4, 10012, 7, 5)]
    assert book.best_ask() is None


def test_cancel_partially_filled_order(book):
    book.submit_market(4, Side.SELL, 10, 4)          # order 1: 20 left
    assert book.cancel(1) is True
    assert book.best_bid() == 10008


def test_cancel_replace_does_not_grow_heap():
    b = OrderBook()
    for i in range(100):
        b.add_order(Order(i, Side.SELL, 10012, 5, i))
        b.cancel(i)
    assert len(b._asks) == 1                         # one entry per price
