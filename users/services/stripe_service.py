import stripe
from django.conf import settings

stripe.api_key = settings.STRIPE_SECRET_KEY


def create_stripe_product(name, description):
    """Создает продукт в Stripe."""
    return stripe.Product.create(name=name, description=description)


def create_stripe_price(product_id, unit_amount, currency="rub"):
    """Создает цену в Stripe. unit_amount передается в копейках."""
    return stripe.Price.create(
        product=product_id,
        unit_amount=unit_amount,
        currency=currency,
    )


def create_stripe_session(
    price_id,
    quantity=1,
    success_url=None,
    cancel_url=None,
):
    """Создает сессию оплаты в Stripe и возвращает ссылку на оплату."""
    return stripe.checkout.Session.create(
        line_items=[
            {
                "price": price_id,
                "quantity": quantity,
            }
        ],
        mode="payment",
        success_url=success_url or settings.STRIPE_SUCCESS_URL,
        cancel_url=cancel_url or settings.STRIPE_CANCEL_URL,
    )


def retrieve_stripe_session(session_id):
    """Получает данные сессии оплаты по идентификатору."""
    return stripe.checkout.Session.retrieve(session_id)
