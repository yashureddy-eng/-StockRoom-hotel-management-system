from decimal import Decimal

from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Product(models.Model):
    UNIT_KG = 'kg'
    UNIT_PCS = 'pcs'
    UNIT_LITRE = 'litre'
    UNIT_DOZEN = 'dozen'
    UNIT_PACKET = 'packet'
    UNIT_BOTTLE = 'bottle'

    UNIT_CHOICES = [
        (UNIT_KG, 'Kilogram'),
        (UNIT_PCS, 'Pieces'),
        (UNIT_LITRE, 'Litre'),
        (UNIT_DOZEN, 'Dozen'),
        (UNIT_PACKET, 'Packet'),
        (UNIT_BOTTLE, 'Bottle'),
    ]

    STORAGE_FRIDGE = 'fridge'
    STORAGE_FREEZER = 'freezer'
    STORAGE_DRY_STORE = 'dry_store'
    STORAGE_COUNTER = 'counter'

    STORAGE_CHOICES = [
        (STORAGE_FRIDGE, 'Fridge'),
        (STORAGE_FREEZER, 'Freezer'),
        (STORAGE_DRY_STORE, 'Dry Store'),
        (STORAGE_COUNTER, 'Counter'),
    ]

    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=50, unique=True, editable=False, blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default=UNIT_PCS)
    min_stock_level = models.PositiveIntegerField(default=10)
    par_level = models.DecimalField(max_digits=12, decimal_places=2, default=10)
    current_stock = models.DecimalField(max_digits=12, decimal_places=2, default=0, editable=False)
    unit_cost = models.DecimalField(
        max_digits=12, decimal_places=2, default=0,
        help_text='Purchase cost per unit — used for inventory value and purchase expenses',
    )
    price = models.DecimalField(
        max_digits=12, decimal_places=2,
        help_text='Legacy/display price field — stock valuation uses unit_cost',
    )
    expiry_date = models.DateField(null=True, blank=True)
    storage_location = models.CharField(
        max_length=50,
        choices=STORAGE_CHOICES,
        default=STORAGE_DRY_STORE,
    )
    reorder_quantity = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.sku})'

    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        if is_new and not self.sku:
            self.sku = f'SR-{self.pk:06d}'
            Product.objects.filter(pk=self.pk).update(sku=self.sku)

    @property
    def is_low_stock(self):
        return self.current_stock <= self.min_stock_level

    @property
    def is_below_par(self):
        return self.current_stock <= Decimal(str(self.par_level))

    @property
    def is_approaching_par(self):
        par = Decimal(str(self.par_level))
        return par > 0 and self.current_stock <= par * Decimal('1.25')

    @property
    def stock_value(self):
        """Inventory asset value = quantity on hand × unit purchase cost."""
        return (Decimal(str(self.current_stock)) * Decimal(str(self.unit_cost))).quantize(Decimal('0.01'))

    def effective_unit_cost(self):
        cost = Decimal(str(self.unit_cost or 0))
        if cost > 0:
            return cost
        return Decimal(str(self.price or 0))


class IngredientCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Ingredient Categories'

    def __str__(self):
        return self.name


class UnitOfMeasure(models.Model):
    name = models.CharField(max_length=50, unique=True)
    abbreviation = models.CharField(max_length=20, unique=True)
    base_unit = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='derived_units'
    )
    conversion_factor = models.DecimalField(max_digits=18, decimal_places=10, default=1)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Units of Measure'

    def __str__(self):
        return f'{self.name} ({self.abbreviation})'

    def to_base(self, quantity):
        from decimal import Decimal
        return Decimal(str(quantity)) * self.conversion_factor

    def from_base(self, base_quantity):
        from decimal import Decimal
        if self.conversion_factor == 0:
            raise ValueError("Cannot convert from zero factor")
        return Decimal(str(base_quantity)) / self.conversion_factor


class Ingredient(models.Model):
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        IngredientCategory, on_delete=models.SET_NULL, null=True, related_name='ingredients'
    )
    base_unit = models.ForeignKey(UnitOfMeasure, on_delete=models.PROTECT, related_name='ingredients')
    supplier_name = models.CharField(max_length=200, blank=True)
    supplier_lead_time_days = models.IntegerField(default=1)
    cost_per_base_unit = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    par_level = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    reorder_quantity = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.base_unit.abbreviation})'


class FoodCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Food Categories'

    def __str__(self):
        return self.name


class RecipeLine(models.Model):
    product = models.ForeignKey('Product', on_delete=models.CASCADE, related_name='product_recipe_lines')
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name='recipe_lines')
    quantity = models.DecimalField(max_digits=12, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasure, on_delete=models.PROTECT)
    note = models.CharField(max_length=200, blank=True)

    class Meta:
        unique_together = ['product', 'ingredient']

    def __str__(self):
        return f'{self.product.name} → {self.quantity} {self.unit.abbreviation} {self.ingredient.name}'

    def quantity_in_base_unit(self):
        return self.unit.to_base(self.quantity)
