import math
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from products.models import Product

from .models import Bill, CustomerOrder, MenuItem, OrderItem, RestaurantTable
from .recipe_services import check_recipe_stock, get_recipe_line_data


def get_servings_available(menu_item, quantity=1):
    lines = get_recipe_line_data(menu_item)
    if not lines:
        return {
            'available': True,
            'status': 'AVAILABLE',
            'item': menu_item.name,
            'servings_available': 999,
            'message': 'Available',
        }

    min_servings = None
    limiting_product = None
    for line in lines:
        available = Decimal(str(line['product'].current_stock))
        qty_used = line['quantity']
        if qty_used <= 0:
            continue
        servings = int(available // qty_used)
        if min_servings is None or servings < min_servings:
            min_servings = servings
            limiting_product = line['ingredient_name']

    min_servings = min_servings or 0
    required_for_qty = quantity

    if min_servings == 0:
        return {
            'available': False,
            'status': 'OUT_OF_STOCK',
            'message': f'{limiting_product or menu_item.name} is out of stock',
            'item': menu_item.name,
            'servings_available': 0,
        }
    if min_servings < required_for_qty:
        return {
            'available': False,
            'status': 'INSUFFICIENT',
            'message': f'Only {min_servings} serving(s) available',
            'max_quantity': min_servings,
            'item': menu_item.name,
            'servings_available': min_servings,
        }
    return {
        'available': True,
        'status': 'AVAILABLE',
        'item': menu_item.name,
        'servings_available': min_servings,
        'message': 'Available',
    }


def menu_item_payload(menu_item):
    stock = get_servings_available(menu_item)
    now = timezone.localtime().time()
    time_ok = True
    if menu_item.available_from and now < menu_item.available_from:
        time_ok = False
    if menu_item.available_till and now > menu_item.available_till:
        time_ok = False
    is_available = (
        menu_item.is_active
        and not menu_item.unavailable_today
        and stock['servings_available'] > 0
        and time_ok
    )
    if menu_item.unavailable_today:
        stock['status'] = 'UNAVAILABLE_TODAY'
    return {
        'id': menu_item.id,
        'name': menu_item.name,
        'price': float(menu_item.price),
        'is_veg': menu_item.is_veg,
        'spice_level': menu_item.spice_level,
        'prep_time': f'{menu_item.preparation_time} min',
        'preparation_time': menu_item.preparation_time,
        'calories': menu_item.calories,
        'is_todays_special': menu_item.is_todays_special,
        'stock_status': stock['status'],
        'servings_available': stock['servings_available'],
        'is_available': is_available,
        'category': menu_item.category,
        'image_url': menu_item.image_url,
        'unavailable_today': menu_item.unavailable_today,
    }


def build_menu_response():
    from django.core.cache import cache

    today = str(timezone.localdate())
    if cache.get('menu_unavailable_reset_date') != today:
        MenuItem.objects.filter(unavailable_today=True).update(unavailable_today=False)
        cache.set('menu_unavailable_reset_date', today, 86400)

    items = MenuItem.objects.filter(is_active=True)
    grouped = {
        'veg': {'starters': [], 'main_course': [], 'rice_bread': [], 'desserts': []},
        'non_veg': {'starters': [], 'main_course': [], 'rice_bread': []},
        'beverages': {'hot': [], 'cold': [], 'juices': []},
        'todays_special': [],
        'kids_menu': [],
    }
    cat_map = {
        'veg_starter': ('veg', 'starters'),
        'veg_main': ('veg', 'main_course'),
        'veg_rice': ('veg', 'rice_bread'),
        'veg_dessert': ('veg', 'desserts'),
        'nonveg_starter': ('non_veg', 'starters'),
        'nonveg_main': ('non_veg', 'main_course'),
        'nonveg_rice': ('non_veg', 'rice_bread'),
        'hot_drinks': ('beverages', 'hot'),
        'cold_drinks': ('beverages', 'cold'),
        'juices': ('beverages', 'juices'),
        'todays_special': ('todays_special', None),
        'kids_menu': ('kids_menu', None),
    }
    for item in items:
        payload = menu_item_payload(item)
        section, subsection = cat_map.get(item.category, (None, None))
        if section == 'todays_special':
            grouped['todays_special'].append(payload)
        elif section == 'kids_menu':
            grouped['kids_menu'].append(payload)
        elif section and subsection:
            grouped[section][subsection].append(payload)
    return grouped


@transaction.atomic
def accept_order(order, chef_user):
    if order.status != CustomerOrder.STATUS_PENDING:
        raise ValueError('Only pending orders can be accepted.')

    for item in order.items.select_related('menu_item').all():
        if not item.menu_item_id:
            continue
        shortages = check_recipe_stock(item.menu_item, item.quantity)
        if shortages:
            names = ', '.join(s['ingredient'] for s in shortages)
            raise ValueError(f'Insufficient stock for {item.item_name}: {names}')

    order.status = CustomerOrder.STATUS_PREPARING
    order.accepted_by = chef_user
    order.accepted_at = timezone.now()
    order.save()
    return order


@transaction.atomic
def mark_item_prepared(order_item, chef_user):
    if order_item.is_prepared:
        raise ValueError(f'{order_item.item_name} is already marked as prepared.')
    if not order_item.menu_item_id:
        raise ValueError('No menu item linked to this order line.')

    from store.models import RecipeConsumptionLog
    from store.services import log_recipe_consumption

    log_recipe_consumption(
        order_item.menu_item,
        order_item.quantity,
        chef_user,
        source=RecipeConsumptionLog.SOURCE_AUTO,
        order_ref=order_item.order.order_no,
    )
    order_item.is_prepared = True
    order_item.save(update_fields=['is_prepared'])
    return order_item


def reject_order(order, reason):
    order.status = CustomerOrder.STATUS_REJECTED
    order.rejection_reason = reason
    order.save()
    if order.table_id:
        active = [
            CustomerOrder.STATUS_OPEN, CustomerOrder.STATUS_PENDING,
            CustomerOrder.STATUS_PREPARING, CustomerOrder.STATUS_READY, CustomerOrder.STATUS_SERVED,
        ]
        if not order.table.orders.filter(status__in=active).exclude(pk=order.pk).exists():
            order.table.mark_free()
    return order


def cancel_order(order):
    if order.status not in (CustomerOrder.STATUS_OPEN, CustomerOrder.STATUS_PENDING):
        raise ValueError('Only open/pending orders can be cancelled.')
    order.status = CustomerOrder.STATUS_CANCELLED
    order.save()
    if order.table_id:
        active = [
            CustomerOrder.STATUS_OPEN, CustomerOrder.STATUS_PENDING,
            CustomerOrder.STATUS_PREPARING, CustomerOrder.STATUS_READY, CustomerOrder.STATUS_SERVED,
        ]
        if not order.table.orders.filter(status__in=active).exclude(pk=order.pk).exists():
            order.table.mark_free()
    return order


@transaction.atomic
def merge_tables(table_ids):
    tables = list(RestaurantTable.objects.filter(pk__in=table_ids).order_by('number'))
    if len(tables) < 2:
        raise ValueError('Select at least 2 tables.')
    primary = tables[0]
    primary.seats = sum(t.seats for t in tables)
    primary.status = RestaurantTable.STATUS_OCCUPIED
    primary.save()
    active_statuses = [
        CustomerOrder.STATUS_OPEN, CustomerOrder.STATUS_PENDING,
        CustomerOrder.STATUS_PREPARING, CustomerOrder.STATUS_READY, CustomerOrder.STATUS_SERVED,
    ]
    for t in tables[1:]:
        t.merged_with = primary
        t.status = RestaurantTable.STATUS_OCCUPIED
        t.save()
        for order in t.orders.filter(status__in=active_statuses):
            order.table = primary
            order.table_number = primary.number
            order.save(update_fields=['table', 'table_number'])
    return primary


def calculate_bill_splits(bill, splits):
    from .models import BillSplit

    order_items = {i.id: i for i in bill.order.items.all()}
    results = []
    for split in splits:
        item_ids = split.get('item_ids', [])
        label = split.get('label', 'Guest')
        subtotal = sum(
            Decimal(str(order_items[iid].line_total))
            for iid in item_ids if iid in order_items
        )
        tax = subtotal * Decimal('0.05')
        total = subtotal + tax
        results.append({
            'label': label,
            'item_ids': item_ids,
            'items': [
                {
                    'id': order_items[iid].id,
                    'item_name': order_items[iid].item_name,
                    'quantity': order_items[iid].quantity,
                    'line_total': float(order_items[iid].line_total),
                }
                for iid in item_ids if iid in order_items
            ],
            'subtotal': float(subtotal),
            'tax_amount': float(tax),
            'total_amount': float(total),
        })
    return results


@transaction.atomic
def save_bill_splits(bill, splits):
    from .models import BillSplit

    BillSplit.objects.filter(bill=bill).delete()
    calculated = calculate_bill_splits(bill, splits)
    saved = []
    for s in calculated:
        obj = BillSplit.objects.create(
            bill=bill,
            label=s['label'],
            item_ids=s['item_ids'],
            subtotal=Decimal(str(s['subtotal'])),
            tax_amount=Decimal(str(s['tax_amount'])),
            total_amount=Decimal(str(s['total_amount'])),
        )
        saved.append(obj)
    return calculated


def mark_order_ready(order):
    order.status = CustomerOrder.STATUS_READY
    order.ready_at = timezone.now()
    order.save()
    return order


def mark_item_ready(order_item):
    order_item.is_ready = True
    order_item.save(update_fields=['is_ready'])
    order = order_item.order
    if not order.items.filter(is_ready=False).exists():
        mark_order_ready(order)
    return order_item


def mark_served(order):
    order.status = CustomerOrder.STATUS_SERVED
    order.served_at = timezone.now()
    order.save()
    return order


def generate_bill(order):
    bill, created = Bill.objects.get_or_create(order=order)
    bill.recalculate_totals()
    return bill


def get_tables_status():
    tables = RestaurantTable.objects.all()
    active_statuses = [
        CustomerOrder.STATUS_OPEN, CustomerOrder.STATUS_PENDING,
        CustomerOrder.STATUS_PREPARING, CustomerOrder.STATUS_READY, CustomerOrder.STATUS_SERVED,
    ]
    result = []
    for table in tables:
        active_order = table.orders.filter(status__in=active_statuses).first()
        result.append({
            'id': table.id,
            'number': table.number,
            'seats': table.seats,
            'status': 'occupied' if active_order else 'free',
            'active_order_id': active_order.id if active_order else None,
            'active_order_status': active_order.status if active_order else None,
        })
    return result
