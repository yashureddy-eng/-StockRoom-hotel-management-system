from django.db.models.signals import post_save
from django.dispatch import receiver

from stock.models import StockMovement

from .services import create_stock_expense_from_movement


@receiver(post_save, sender=StockMovement)
def auto_create_stock_expense(sender, instance, created, **kwargs):
    """Single entry point: record purchase expense for IN movements only (not OUT/RECIPE/WASTE)."""
    if created and instance.movement_type == StockMovement.TYPE_IN:
        create_stock_expense_from_movement(instance)
