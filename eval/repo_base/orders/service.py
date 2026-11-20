"""Order lifecycle orchestration."""
import uuid
from typing import Optional

from .models import Order, OrderStatus, Payment
from .pricing import compute_total_cents
from .repository import OrderRepository
from .validation import ValidationError, validate_order, validate_transition


class PaymentDeclined(Exception):
    pass


class OrderService:
    def __init__(self, repository: OrderRepository, payment_gateway=None):
        self.repository = repository
        self.payment_gateway = payment_gateway

    def create_order(self, customer, items, currency: str = "USD") -> Order:
        order = Order(
            order_id=str(uuid.uuid4()),
            customer=customer,
            items=list(items),
            currency=currency,
        )
        validate_order(order)
        return self.repository.save(order)

    def quote(self, order_id: str) -> dict:
        order = self.repository.get(order_id)
        return compute_total_cents(order)

    def submit_for_payment(self, order_id: str) -> Order:
        order = self.repository.get(order_id)
        validate_transition(order, OrderStatus.PENDING_PAYMENT)
        validate_order(order)
        order.status = OrderStatus.PENDING_PAYMENT
        return self.repository.save(order)

    def pay(self, order_id: str, provider_token: str) -> Payment:
        order = self.repository.get(order_id)
        if order.status != OrderStatus.PENDING_PAYMENT:
            raise ValidationError(
                f"order {order_id} is not awaiting payment", field="status"
            )

        breakdown = compute_total_cents(order)
        amount = breakdown["total_cents"]

        result = self.payment_gateway.charge(
            token=provider_token, amount_cents=amount, currency=order.currency
        )
        payment = Payment(
            payment_id=result["id"],
            order_id=order.order_id,
            amount_cents=amount,
            currency=order.currency,
            provider=result.get("provider", "unknown"),
            captured=result.get("captured", False),
            failure_reason=result.get("failure_reason"),
        )
        self.repository.record_payment(payment)

        if not payment.captured:
            raise PaymentDeclined(payment.failure_reason or "payment was declined")

        order.mark_paid()
        self.repository.save(order)
        return payment

    def cancel(self, order_id: str, reason: str = "") -> Order:
        order = self.repository.get(order_id)
        validate_transition(order, OrderStatus.CANCELLED)
        order.status = OrderStatus.CANCELLED
        if reason:
            order.notes = reason
        return self.repository.save(order)

    def fulfill(self, order_id: str) -> Order:
        order = self.repository.get(order_id)
        if order.status != OrderStatus.PAID:
            raise ValidationError(
                f"cannot fulfill an order in status {order.status.value}", field="status"
            )
        order.status = OrderStatus.FULFILLED
        return self.repository.save(order)
