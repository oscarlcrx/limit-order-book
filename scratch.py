from orderbook.book import OrderBook
from orderbook.order import Order, Side

book = OrderBook()
book.add_order(Order(1, Side.BUY, 10010, 30, 1))
book.add_order(Order(2, Side.BUY, 10008, 70, 2))
book.add_order(Order(3, Side.SELL, 10012, 20, 3))

print(book.cancel(1))          # cancel the only order at 10010
print(book.best_bid())
print(book.cancel(1))          # cancel it again
book.add_order(Order(4, Side.BUY, 10008, 10, 4))
book.cancel(2)                 # order 2 is now dead, at the FRONT of 10008
print(book.submit_market(9, Side.SELL, 5, 9))