from decimal import Decimal

from django.db import transaction
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from .models import OrderItem
from .recipe_services import get_recipe_lines
from products.models import UnitOfMeasure
from stock.models import StockLedger


@receiver(pre_save, sender=OrderItem)
def track_orderitem_status(sender, instance, **kwargs):
    if not instance.pk:
        instance._previous_is_ready = False
        instance._previous_is_prepared = False
        return
    try:
        previous = sender.objects.get(pk=instance.pk)
    except sender.DoesNotExist:
        instance._previous_is_ready = False
        instance._previous_is_prepared = False
    else:
        instance._previous_is_ready = previous.is_ready
        instance._previous_is_prepared = previous.is_prepared


def _get_order_property(order):
    if getattr(order, 'property', None):
        return order.property
    order_table = getattr(order, 'table', None)
    if order_table is not None and getattr(order_table, 'property', None):
        return order_table.property
    accepted_profile = getattr(getattr(order, 'accepted_by', None), 'profile', None)
    if accepted_profile and getattr(accepted_profile, 'property', None):
        return accepted_profile.property
    waiter_profile = getattr(getattr(order, 'waiter', None), 'profile', None)
    if waiter_profile and getattr(waiter_profile, 'property', None):
        return waiter_profile.property
    raise ValueError('Order has no associated property for stock ledger entries.')


def _get_recorded_by(order):
    return order.accepted_by or order.waiter


def _consume_recipe_lines(order_item, lines, prop, recorded_by):
    reference = f'ORDER-{order_item.order.order_no}-{order_item.pk}'
    for line in lines:
        if not getattr(line, 'ingredient', None):
            continue

        qty = Decimal(str(line.quantity)) * order_item.quantity
        if qty <= 0:
            continue

        try:
            unit_entered = UnitOfMeasure.objects.get(abbreviation=line.unit)
        except UnitOfMeasure.DoesNotExist:
            unit_entered = line.ingredient.base_unit

        quantity_in_base = unit_entered.to_base(qty)

        StockLedger.objects.create(
            property=prop,
            ingredient=line.ingredient,
            transaction_type=StockLedger.TRANSACTION_CONSUME,
            quantity_entered=quantity_in_base,
            unit_entered=line.ingredient.base_unit,
            unit_cost=line.ingredient.cost_per_base_unit,
            reference=reference,
            note=f'Recipe consumption for {order_item.menu_item.name}',
            expected_quantity=quantity_in_base,
            recorded_by=recorded_by,
            order_item=order_item,
        )


@receiver(post_save, sender=OrderItem)
def consume_recipe_ingredients(sender, instance, created, **kwargs):
    if created:
        return

    previous_ready = getattr(instance, '_previous_is_ready', False)
    previous_prepared = getattr(instance, '_previous_is_prepared', False)
    became_ready = not previous_ready and instance.is_ready
    became_prepared = not previous_prepared and instance.is_prepared

    if not (became_ready or became_prepared):
        return

    reference = f'ORDER-{instance.order.order_no}-{instance.pk}'
    if StockLedger.objects.filter(
        order_item=instance,
        transaction_type=StockLedger.TRANSACTION_CONSUME,
        reference=reference,
    ).exists():
        return

    try:
        prop = _get_order_property(instance.order)
    except ValueError:
        return

    if instance.menu_item_id is None:
        return

    recipe_lines = get_recipe_lines(instance.menu_item)
    if not recipe_lines:
        return

    recorded_by = _get_recorded_by(instance.order) or instance.order.waiter

    with transaction.atomic():
        _consume_recipe_lines(instance, recipe_lines, prop, recorded_by)
