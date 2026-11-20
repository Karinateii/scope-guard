"""In-memory persistence for orders and payments."""
from typing import Dict, List, Optional

from .models import Order, OrderStatus, Payment


class OrderNotFound(KeyError):
    pass


class OrderRepository:
    def __init__(self):
        self._orders: Dict[str, Order] = {}
        self._payments: Dict[str, List[Payment]] = {}

    def save(self, order: Order) -> Order:
        self._orders[order.order_id] = order
        return order

    def get(self, order_id: str) -> Order:
        try:
            return self._orders[order_id]
        except KeyError:
            raise OrderNotFound(f"no order with id {order_id}") from None

    def find_by_customer(self, customer_id: str) -> List[Order]:
        return [
            o for o in self._orders.values() if o.customer.customer_id == customer_id
        ]

    def find_by_status(self, status: OrderStatus) -> List[Order]:
        return [o for o in self._orders.values() if o.status == status]

    def record_payment(self, payment: Payment) -> Payment:
        self._payments.setdefault(payment.order_id, []).append(payment)
        return payment

    def payments_for(self, order_id: str) -> List[Payment]:
        return list(self._payments.get(order_id, []))

    def captured_total_cents(self, order_id: str) -> int:
        return sum(p.amount_cents for p in self.payments_for(order_id) if p.captured)

    def delete(self, order_id: str) -> None:
        self._orders.pop(order_id, None)
        self._payments.pop(order_id, None)
