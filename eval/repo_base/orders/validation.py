"""Input validation for orders and customers."""
import re

from .models import Order, OrderStatus

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-zA-Z]{2,}$")

SUPPORTED_CURRENCIES = frozenset({"USD", "EUR", "GBP"})

# ISO 3166-1 alpha-2 codes we are licensed to sell into.
SUPPORTED_COUNTRIES = frozenset({"US", "CA", "GB", "DE", "FR", "NL", "IE"})

MAX_LINE_ITEMS = 50
MAX_QUANTITY_PER_LINE = 999


class ValidationError(Exception):
    """Raised when an order or customer fails validation."""

    def __init__(self, message, field=None):
        super().__init__(message)
        self.field = field


def validate_email(email: str) -> None:
    if not email:
        raise ValidationError("email is required", field="email")
    if not EMAIL_RE.match(email):
        raise ValidationError(f"invalid email address: {email}", field="email")


def validate_customer(customer) -> None:
    validate_email(customer.email)
    if customer.country_code not in SUPPORTED_COUNTRIES:
        raise ValidationError(
            f"country {customer.country_code} is not supported", field="country_code"
        )
    if customer.is_business and not customer.tax_id:
        raise ValidationError("business customers require a tax_id", field="tax_id")


def validate_line_items(items) -> None:
    if not items:
        raise ValidationError("order must contain at least one line item", field="items")
    if len(items) > MAX_LINE_ITEMS:
        raise ValidationError(
            f"order exceeds the {MAX_LINE_ITEMS} line item limit", field="items"
        )
    seen_skus = set()
    for item in items:
        if item.quantity <= 0:
            raise ValidationError(f"quantity for {item.sku} must be positive", field="quantity")
        if item.quantity > MAX_QUANTITY_PER_LINE:
            raise ValidationError(
                f"quantity for {item.sku} exceeds {MAX_QUANTITY_PER_LINE}", field="quantity"
            )
        if item.unit_price_cents < 0:
            raise ValidationError(f"unit price for {item.sku} cannot be negative", field="price")
        if item.discount_cents < 0:
            raise ValidationError(f"discount for {item.sku} cannot be negative", field="discount")
        if item.sku in seen_skus:
            raise ValidationError(f"duplicate line item for sku {item.sku}", field="sku")
        seen_skus.add(item.sku)


def validate_order(order: Order) -> None:
    if order.currency not in SUPPORTED_CURRENCIES:
        raise ValidationError(f"unsupported currency: {order.currency}", field="currency")
    validate_customer(order.customer)
    validate_line_items(order.items)


def validate_transition(order: Order, target: OrderStatus) -> None:
    if order.status == target:
        raise ValidationError(f"order is already {target.value}", field="status")
    if target == OrderStatus.CANCELLED and not order.can_cancel():
        raise ValidationError(
            f"order in status {order.status.value} can no longer be cancelled", field="status"
        )
