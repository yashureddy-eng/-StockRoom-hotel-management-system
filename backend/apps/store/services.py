from datetime import datetime
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from orders.models import MenuItem
from orders.recipe_services import check_recipe_stock, get_recipe_line_data, InsufficientStockError
from stock.models import StockMovement
from suppliers.models import PurchaseOrder, Supplier

from .models import (
    DeliveryReceipt,
    DeliveryReceiptLine,
    KitchenIssueLine,
    KitchenIssueSlip,
    PurchaseRequest,
    PurchaseRequestLine,
    ReconciliationLine,
    ReconciliationPeriod,
    RecipeConsumptionLog,
    StockAlertNotification,
)


@transaction.atomic
def receive_delivery(user, lines_data, purchase_order_id=None, purchase_request_id=None, notes=''):
    from products.models import Product

    receipt = DeliveryReceipt.objects.create(
        purchase_order_id=purchase_order_id,
        purchase_request_id=purchase_request_id,
        received_by=user,
        notes=notes,
    )
    po = None
    if purchase_order_id:
        po = PurchaseOrder.objects.select_for_update().get(pk=purchase_order_id)

    for line_data in lines_data:
        product_id = line_data['product_id']
        qty_received = Decimal(str(line_data.get('quantity_received', 0)))
        qty_short = Decimal(str(line_data.get('quantity_short', 0)))
        qty_damaged = Decimal(str(line_data.get('quantity_damaged', 0)))
        qty_ordered = Decimal(str(line_data.get('quantity_ordered', qty_received + qty_short + qty_damaged)))

        DeliveryReceiptLine.objects.create(
            receipt=receipt,
            product_id=product_id,
            quantity_ordered=qty_ordered,
            quantity_received=qty_received,
            quantity_short=qty_short,
            quantity_damaged=qty_damaged,
            notes=line_data.get('notes', ''),
        )

        if qty_received > 0:
            product = Product.objects.get(pk=product_id)
            line_unit_cost = line_data.get('unit_cost')
            if line_unit_cost is not None:
                unit_cost = Decimal(str(line_unit_cost))
            elif po and po.product_id == product_id and po.unit_cost:
                unit_cost = Decimal(str(po.unit_cost))
            else:
                unit_cost = product.effective_unit_cost()

            StockMovement.objects.create(
                product_id=product_id,
                movement_type=StockMovement.TYPE_IN,
                quantity=qty_received,
                unit_cost=unit_cost,
                reason=f'Delivery {receipt.receipt_no}' + (f' — short {qty_short}' if qty_short else ''),
                reference_no=receipt.receipt_no,
                performed_by=user,
            )

        if qty_damaged > 0:
            StockMovement.objects.create(
                product_id=product_id,
                movement_type=StockMovement.TYPE_DEFECT,
                quantity=qty_damaged,
                reason=f'Damaged on delivery {receipt.receipt_no}',
                reference_no=receipt.receipt_no,
                performed_by=user,
            )

        if po and po.product_id == product_id and qty_received > 0:
            po.quantity_received = Decimal(str(po.quantity_received)) + qty_received
            if po.quantity_received >= po.quantity_ordered:
                po.status = PurchaseOrder.STATUS_COMPLETED
            else:
                po.status = PurchaseOrder.STATUS_PARTIAL
            po.save(update_fields=['quantity_received', 'status'])

    return receipt


@transaction.atomic
def create_kitchen_issue(user, lines_data, slip_no='', manual_entry=False, notes=''):
    if not slip_no:
        last = KitchenIssueSlip.objects.order_by('-id').first()
        slip_no = f'IS-{(last.id + 1) if last else 1:05d}'
    slip = KitchenIssueSlip.objects.create(
        slip_no=slip_no,
        issued_by=user,
        manual_entry=manual_entry,
        notes=notes,
    )
    for line_data in lines_data:
        qty = Decimal(str(line_data['quantity']))
        KitchenIssueLine.objects.create(slip=slip, product_id=line_data['product_id'], quantity=qty)
        StockMovement.objects.create(
            product_id=line_data['product_id'],
            movement_type=StockMovement.TYPE_KITCHEN_ISSUE,
            quantity=qty,
            reason=f'Kitchen issue slip {slip.slip_no}',
            reference_no=slip.slip_no,
            performed_by=user,
        )
    return slip


@transaction.atomic
def log_recipe_consumption(menu_item, quantity, user, source=RecipeConsumptionLog.SOURCE_MANUAL, order_ref=''):
    shortages = check_recipe_stock(menu_item, quantity)
    if shortages:
        raise InsufficientStockError(shortages)

    log = RecipeConsumptionLog.objects.create(
        menu_item=menu_item,
        quantity_prepared=quantity,
        source=source,
        order_ref=order_ref,
        logged_by=user,
    )
    for line in get_recipe_line_data(menu_item):
        qty = line['quantity'] * quantity
        if qty <= 0:
            continue
        StockMovement.objects.create(
            product=line['product'],
            movement_type=StockMovement.TYPE_RECIPE,
            quantity=qty,
            reason=f'Recipe: {menu_item.name} x{quantity} ({source})',
            reference_no=order_ref or f'RCP-{log.id}',
            performed_by=user,
        )
    build_stock_alerts()
    return log


@transaction.atomic
def batch_log_recipe_consumption(items, user, source=RecipeConsumptionLog.SOURCE_MANUAL):
    """items: list of {'menu_item_id': int, 'quantity': int}"""
    from orders.models import MenuItem

    all_shortages = []
    menu_items = []
    for entry in items:
        menu_item = MenuItem.objects.get(pk=entry['menu_item_id'])
        qty = int(entry.get('quantity', 1))
        shortages = check_recipe_stock(menu_item, qty)
        if shortages:
            all_shortages.extend([{**s, 'menu_item': menu_item.name} for s in shortages])
        menu_items.append((menu_item, qty))

    if all_shortages:
        raise InsufficientStockError(all_shortages)

    logs = []
    for menu_item, qty in menu_items:
        logs.append(log_recipe_consumption(menu_item, qty, user, source=source))
    return logs


@transaction.atomic
def record_wastage_spoilage(user, product_id, quantity, movement_type, reason, reference_no=''):
    return StockMovement.objects.create(
        product_id=product_id,
        movement_type=movement_type,
        quantity=Decimal(str(quantity)),
        reason=reason,
        reference_no=reference_no,
        performed_by=user,
    )


def calculate_usage_rate(product, days=7):
    since = timezone.now() - timezone.timedelta(days=days)
    consumption_types = [
        StockMovement.TYPE_OUT,
        StockMovement.TYPE_KITCHEN_ISSUE,
        StockMovement.TYPE_RECIPE,
        StockMovement.TYPE_WASTE,
        StockMovement.TYPE_SPOILAGE,
    ]
    total = sum(
        Decimal(str(m.quantity))
        for m in product.movements.filter(
            movement_type__in=consumption_types,
            timestamp__gte=since,
        )
    )
    daily = total / Decimal(str(days)) if days else Decimal('0')
    return daily


def build_stock_alerts():
    from products.models import Product

    alerts = []
    today = timezone.localdate()
    for product in Product.objects.all():
        daily_usage = calculate_usage_rate(product)
        par = Decimal(str(product.par_level))
        stock = Decimal(str(product.current_stock))

        if stock <= par:
            days_left = int(stock / daily_usage) if daily_usage > 0 else 999
            weekday = (today + timezone.timedelta(days=days_left)).strftime('%A') if days_left < 30 else 'N/A'
            msg = (
                f"{product.name} has breached par level ({par} {product.unit}). "
                f"Current: {stock}. "
            )
            if daily_usage > 0:
                msg += f"At {daily_usage:.1f}/day usage, runs out before {weekday}."
            else:
                msg += "No recent usage recorded."
            alert, _ = StockAlertNotification.objects.update_or_create(
                product=product,
                alert_level=StockAlertNotification.LEVEL_BREACHED,
                is_acknowledged=False,
                defaults={
                    'message': msg,
                    'notify_roles': 'manager,admin,chef,staff',
                    'action_required': 'Raise purchase request or receive delivery',
                },
            )
            alerts.append(alert)
        elif product.is_approaching_par:
            days_left = int((stock - par) / daily_usage) if daily_usage > 0 else 99
            msg = (
                f"{product.name} approaching par ({par} {product.unit}). "
                f"Current: {stock}. ~{days_left} days buffer at current usage."
            )
            alert, _ = StockAlertNotification.objects.update_or_create(
                product=product,
                alert_level=StockAlertNotification.LEVEL_APPROACHING,
                is_acknowledged=False,
                defaults={
                    'message': msg,
                    'notify_roles': 'manager,admin,chef',
                    'action_required': 'Plan purchase before stock breaches par',
                },
            )
            alerts.append(alert)
    return alerts


@transaction.atomic
def submit_purchase_request(request_obj):
    request_obj.status = PurchaseRequest.STATUS_PENDING_FB
    request_obj.save(update_fields=['status', 'updated_at'])
    return request_obj


@transaction.atomic
def approve_purchase_request_fb(request_obj, reviewer, lines_approved, notes=''):
    for line_id, qty in lines_approved.items():
        line = request_obj.lines.get(pk=line_id)
        line.quantity_approved = Decimal(str(qty))
        line.save(update_fields=['quantity_approved'])
    request_obj.status = PurchaseRequest.STATUS_PENDING_PURCHASE
    request_obj.fb_reviewer = reviewer
    request_obj.fb_reviewed_at = timezone.now()
    request_obj.fb_notes = notes
    request_obj.save()
    return request_obj


@transaction.atomic
def reject_purchase_request(request_obj, reviewer, notes=''):
    request_obj.status = PurchaseRequest.STATUS_REJECTED
    request_obj.fb_reviewer = reviewer
    request_obj.fb_reviewed_at = timezone.now()
    request_obj.fb_notes = notes
    request_obj.save()
    return request_obj


@transaction.atomic
def convert_request_to_po(request_obj, reviewer, supplier_id):
    supplier = Supplier.objects.get(pk=supplier_id)
    pos = []
    for line in request_obj.lines.all():
        qty = line.quantity_approved or line.quantity_requested
        if qty <= 0:
            continue
        po = PurchaseOrder.objects.create(
            supplier=supplier,
            product=line.product,
            quantity_ordered=qty,
            unit_cost=line.product.effective_unit_cost(),
        )
        pos.append(po)
    request_obj.status = PurchaseRequest.STATUS_CONVERTED
    request_obj.purchase_reviewer = reviewer
    request_obj.purchase_reviewed_at = timezone.now()
    request_obj.save()
    return pos


@transaction.atomic
def generate_reconciliation(user, year, month):
    from django.db.models import Sum
    from products.models import Product

    period, _ = ReconciliationPeriod.objects.get_or_create(
        year=year, month=month,
        defaults={'generated_by': user},
    )
    start = timezone.make_aware(datetime(year, month, 1))
    if month == 12:
        end = timezone.make_aware(datetime(year + 1, 1, 1))
    else:
        end = timezone.make_aware(datetime(year, month + 1, 1))

    actual_types = [
        StockMovement.TYPE_OUT, StockMovement.TYPE_KITCHEN_ISSUE,
        StockMovement.TYPE_RECIPE, StockMovement.TYPE_WASTE, StockMovement.TYPE_SPOILAGE,
    ]

    for product in Product.objects.all():
        theoretical = RecipeConsumptionLog.objects.filter(
            created_at__gte=start, created_at__lt=end,
            menu_item__ingredients__product=product,
        ).aggregate(total=Sum('quantity_prepared'))['total'] or 0

        recipe_qty = Decimal('0')
        for log in RecipeConsumptionLog.objects.filter(created_at__gte=start, created_at__lt=end).select_related('menu_item'):
            for line in get_recipe_line_data(log.menu_item):
                if line['product'].id == product.id:
                    recipe_qty += line['quantity'] * log.quantity_prepared
        theoretical = recipe_qty

        actual = sum(
            Decimal(str(m.quantity))
            for m in product.movements.filter(movement_type__in=actual_types, timestamp__gte=start, timestamp__lt=end)
        )
        variance = actual - theoretical
        ReconciliationLine.objects.update_or_create(
            period=period, product=product,
            defaults={'theoretical_qty': theoretical, 'actual_qty': actual, 'variance': variance},
        )
    return period
