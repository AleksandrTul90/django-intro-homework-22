from django.conf import settings
from django.core.cache import cache

from catalog.models import Category, Product


def get_products_by_category(category_id):
    cache_key = f'category_{category_id}'
    products = cache.get(cache_key)

    if products is not None:
        return products

    try:
        category = Category.objects.get(id=category_id)
    except Category.DoesNotExist:
        return []

    products = list(Product.objects.filter(category=category))
    cache.set(cache_key, products, timeout=settings.CACHE_TTL)
    return products
