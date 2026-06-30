from decimal import Decimal

from products.models import Product

from .models import MenuItem, MenuItemIngredient, Recipe, RecipeLine


class InsufficientStockError(Exception):
    def __init__(self, shortages):
        self.shortages = shortages
        msg = '; '.join(
            f"{s['ingredient']}: need {s['needed']} {s['unit']}, have {s['available']}"
            for s in shortages
        )
        super().__init__(f'Insufficient stock — {msg}')


def get_recipe_lines(menu_item):
    """Return RecipeLine queryset for a menu item, with legacy fallback."""
    try:
        recipe = menu_item.recipe
        lines = recipe.lines.select_related('product', 'ingredient')
        if lines.exists():
            return lines
    except Recipe.DoesNotExist:
        pass
    return None


def get_recipe_line_data(menu_item):
    """Return list of dicts with product, ingredient_name, ingredient, quantity, unit."""
    lines = get_recipe_lines(menu_item)
    if lines is not None:
        return [
            {
                'product': line.product,
                'ingredient': line.ingredient,
                'ingredient_name': line.ingredient_name,
                'quantity': Decimal(str(line.quantity)),
                'unit': line.unit,
            }
            for line in lines
            if line.ingredient is not None
        ]
    return [
        {
            'product': ing.product,
            'ingredient_name': ing.product.name,
            'quantity': Decimal(str(ing.quantity_used)),
            'unit': ing.product.unit,
        }
        for ing in menu_item.ingredients.select_related('product')
    ]


def check_recipe_stock(menu_item, quantity=1):
    shortages = []
    qty = Decimal(str(quantity))
    for line in get_recipe_line_data(menu_item):
        needed = line['quantity'] * qty
        available = Decimal(str(line['product'].current_stock))
        if available < needed:
            shortages.append({
                'ingredient': line['ingredient_name'],
                'product_id': line['product'].id,
                'needed': float(needed),
                'available': float(available),
                'unit': line['unit'],
            })
    return shortages


def ensure_recipe(menu_item):
    recipe, _ = Recipe.objects.get_or_create(menu_item=menu_item)
    return recipe


def sync_recipe_from_legacy(menu_item):
    """Copy MenuItemIngredient rows into Recipe/RecipeLine if recipe is empty."""
    recipe = ensure_recipe(menu_item)
    if recipe.lines.exists():
        return recipe
    from products.models import Ingredient

    for ing in menu_item.ingredients.select_related('product'):
        ingredient = Ingredient.objects.filter(name__iexact=ing.product.name).first()
        if ingredient is None:
            continue
        RecipeLine.objects.create(
            recipe=recipe,
            product=ing.product,
            ingredient=ingredient,
            quantity=ing.quantity_used,
            unit=ing.product.unit,
        )
    return recipe
