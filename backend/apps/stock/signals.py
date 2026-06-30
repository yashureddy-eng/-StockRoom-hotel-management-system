from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models import Sum

from .models import StockLedger, StockBalance


@receiver(post_save, sender=StockLedger)
def update_stock_balance(sender, instance, created, **kwargs):
    # Recompute balance for this property + ingredient
    if not created:
        return
    agg = StockLedger.objects.filter(property=instance.property, ingredient=instance.ingredient).aggregate(
        total=Sum('quantity_in_base_unit')
    )
    total = agg.get('total') or 0
    obj, _ = StockBalance.objects.get_or_create(property=instance.property, ingredient=instance.ingredient)
    obj.balance_in_base_unit = total
    obj.save()
