"""Signals for storefront cache invalidation."""

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from main_site.cache import invalidate_shared_content_cache

from .models import MerchProduct, MerchVariant, Product


@receiver(post_save, sender=Product)
@receiver(post_delete, sender=Product)
@receiver(post_save, sender=MerchProduct)
@receiver(post_delete, sender=MerchProduct)
@receiver(post_save, sender=MerchVariant)
@receiver(post_delete, sender=MerchVariant)
def invalidate_storefront_content_cache(**kwargs) -> None:
    """Invalidate shared main-site content whenever storefront products change."""
    del kwargs
    invalidate_shared_content_cache()
