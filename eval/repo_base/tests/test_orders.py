"""Tests for the order service."""
import pytest

from orders.models import Customer, LineItem, OrderStatus
from orders.pricing import compute_total_cents, volume_discount_cents
from orders.repository import OrderRepository
from orders.service import OrderService
from orders.validation import ValidationError, validate_order


class FakeGateway:
    def __init__(self, captured=True, failure_reason=None):
        self.captured = captured
        self.failure_reason = failure_reason
        self.calls = []

    def charge(self, token, amount_cents, currency):
        self.calls.append((token, amount_cents, currency))
        return {
            "id": "pay_test_1",
            "provider": "fake",
            "captured": self.captured,
            "failure_reason": self.failure_reason,
        }


def make_customer(**kwargs):
    defaults = dict(customer_id="cus_1", email="a@example.com", country_code="US")
    defaults.update(kwargs)
    return Customer(**defaults)


def make_items(n=1, quantity=1, price=1000):
    return [LineItem(sku=f"SKU{i}", quantity=quantity, unit_price_cents=price) for i in range(n)]


@pytest.fixture
def service():
    return OrderService(OrderRepository(), FakeGateway())


def test_create_order_persists(service):
    order = service.create_order(make_customer(), make_items())
    assert service.repository.get(order.order_id) is order
    assert order.status == OrderStatus.DRAFT


def test_create_order_rejects_empty_items(service):
    with pytest.raises(ValidationError):
        service.create_order(make_customer(), [])


def test_create_order_rejects_unsupported_country(service):
    with pytest.raises(ValidationError):
        service.create_order(make_customer(country_code="JP"), make_items())


def test_business_customer_requires_tax_id(service):
    with pytest.raises(ValidationError):
        service.create_order(make_customer(is_business=True), make_items())


def test_duplicate_sku_rejected(service):
    items = [
        LineItem(sku="DUP", quantity=1, unit_price_cents=100),
        LineItem(sku="DUP", quantity=2, unit_price_cents=100),
    ]
    with pytest.raises(ValidationError):
        service.create_order(make_customer(), items)


def test_free_shipping_threshold(service):
    order = service.create_order(make_customer(), make_items(quantity=1, price=6000))
    assert compute_total_cents(order)["shipping_cents"] == 0


def test_shipping_charged_below_threshold(service):
    order = service.create_order(make_customer(), make_items(quantity=1, price=1000))
    assert compute_total_cents(order)["shipping_cents"] == 599


def test_volume_discount_tiers(service):
    order = service.create_order(make_customer(), make_items(quantity=10, price=100))
    assert volume_discount_cents(order) > 0


def test_business_reverse_charge_zero_tax(service):
    customer = make_customer(country_code="DE", is_business=True, tax_id="DE123")
    order = service.create_order(customer, make_items(price=10000))
    assert compute_total_cents(order)["tax_cents"] == 0


def test_pay_marks_order_paid(service):
    order = service.create_order(make_customer(), make_items())
    service.submit_for_payment(order.order_id)
    service.pay(order.order_id, "tok_ok")
    assert service.repository.get(order.order_id).status == OrderStatus.PAID


def test_cancel_after_payment_rejected(service):
    order = service.create_order(make_customer(), make_items())
    service.submit_for_payment(order.order_id)
    service.pay(order.order_id, "tok_ok")
    with pytest.raises(ValidationError):
        service.cancel(order.order_id)


def test_fulfill_requires_paid(service):
    order = service.create_order(make_customer(), make_items())
    with pytest.raises(ValidationError):
        service.fulfill(order.order_id)
