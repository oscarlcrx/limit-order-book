from orderbook.book import OrderBook
from orderbook.order import Order, Side

book = OrderBook()
book.add_order(Order(1, Side.BUY, 10010, 30, 1))
book.add_order(Order(2, Side.BUY, 10008, 70, 2))
book.add_order(Order(3, Side.SELL, 10012, 20, 3))

s = Order(7, Side.SELL, 10009, 50, 7)
print(book.submit_limit(s))
print(s.remaining, book.best_bid())
print(book.best_ask())