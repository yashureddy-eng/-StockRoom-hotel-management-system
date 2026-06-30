# GitHub Copilot Master Prompt — StockRoom (Hotel Raw Material Management)
### Terralogic Engineering Hiring · Build-a-thon · Fresher Track

---

## 🔴 MOST IMPORTANT RULE — READ FIRST

**DO NOT remove, rename, or break anything that already exists.**
The following are already working — treat them as locked:

| What exists | File / Location | Status |
|---|---|---|
| Custom `User` model with 6 roles | `apps/accounts/models.py` | ✅ LOCKED |
| `UserProfile` model (phone, department) | `apps/accounts/models.py` | ✅ LOCKED |
| JWT Login / Register / UserList views | `apps/accounts/views.py` | ✅ LOCKED |
| All permission classes (IsAdmin, IsChef, IsManagerOrAdmin, etc.) | `apps/accounts/permissions.py` | ✅ LOCKED |
| All serializers (UserSerializer, RegisterSerializer, CustomTokenObtainPairSerializer) | `apps/accounts/serializers.py` | ✅ LOCKED |
| `seed_users` management command | `apps/accounts/management/commands/seed_users.py` | ✅ LOCKED |
| `EarningsRecord`, `StockExpense`, `DailySummary` models | `apps/financials/migrations/0001_initial.py` | ✅ LOCKED |
| `financials` app signals import in `apps.py` | `apps/financials/apps.py` | ✅ LOCKED |
| Database config (MySQL, DB_NAME=stockroom_db) | `backend/.env` | ✅ LOCKED |

The financials migration already depends on `orders`, `products`, and `stock` apps.  
That means those three apps **must exist and have matching models**. Build them — do not touch what is already there.

---

## 🏨 What This System Is

**StockRoom** is a Hotel Raw Material Management System for **Terralogic Engineering Hiring**.

It solves a real problem: **hotels bleed money because nobody tracks what goes in and out of the kitchen store in real time.** Ingredients are over-ordered, stock expires, wastage goes unrecorded, and by month-end the food-cost percentage is wrong and nobody can explain why.

This system fixes that with **four connected surfaces over one shared live stock ledger**:

| Surface | Used by | Device |
|---|---|---|
| **Store App** | Kavitha — Store Keeper | Mobile / Tablet |
| **Chef View** | Ramesh — Head Chef | Mobile |
| **Manager Dashboard** | Arjun — F&B Manager | Web / Phone |
| **Purchase Console** | Meena — Purchase Manager (chain) | Web |

**The core engineering constraint:** Stock balance is never stored as a single mutable number. It is always the **sum of an immutable transaction ledger** (receive, issue, consume, waste, adjust). Every balance must be explainable and auditable.

---

## 👥 User Roles (Already in Code — DO NOT Change)

```python
ROLE_ADMIN = 'admin'          # Full system access
ROLE_MANAGER = 'manager'      # F&B Manager — Arjun (cost tracking, alerts, approvals)
ROLE_CHEF = 'chef'            # Head Chef — Ramesh (check stock, plan menu, flag needs)
ROLE_KITCHEN_STAFF = 'kitchen_staff'   # Kitchen operations
ROLE_WAITER = 'waiter'        # Front of house
ROLE_STAFF = 'staff'          # Store Keeper — Kavitha (receive, issue, adjust)
```

> Map StockRoom personas to roles: **Kavitha (store keeper) = staff**, **Ramesh (chef) = chef**, **Arjun (F&B manager) = manager**, **Meena (purchase manager chain) = admin**

---

## 🗂️ Apps to Build

### App 1: `products` — Ingredients & Menu Items

This app holds every ingredient (raw material) and menu dish. It is the master catalog.

#### Models to create:

```python
# apps/products/models.py

from django.db import models
from django.conf import settings


class IngredientCategory(models.Model):
    """Category of raw materials — e.g., Dairy, Vegetables, Spices, Meat"""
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
    """
    Units with conversion support.
    e.g., kg base unit; g = 0.001 kg; piece = None (non-convertible).
    Conversions must live in the model, never pushed to the user.
    """
    name = models.CharField(max_length=50, unique=True)   # "kilogram", "gram", "litre", "piece"
    abbreviation = models.CharField(max_length=20, unique=True)  # "kg", "g", "L", "pcs"
    base_unit = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='derived_units'
    )  # If None, this IS the base unit
    conversion_factor = models.DecimalField(
        max_digits=18, decimal_places=10, default=1
    )  # Multiply by this to get base unit quantity

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Units of Measure'

    def __str__(self):
        return f'{self.name} ({self.abbreviation})'

    def to_base(self, quantity):
        """Convert a quantity in this unit to the base unit quantity."""
        from decimal import Decimal
        return Decimal(str(quantity)) * self.conversion_factor

    def from_base(self, base_quantity):
        """Convert a base unit quantity back to this unit."""
        from decimal import Decimal
        if self.conversion_factor == 0:
            raise ValueError("Cannot convert from zero factor")
        return Decimal(str(base_quantity)) / self.conversion_factor


class Ingredient(models.Model):
    """
    A raw material / ingredient stocked in the hotel kitchen store.
    Stock balance is NOT stored here — it lives in StockLedger (stock app).
    """
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        IngredientCategory, on_delete=models.SET_NULL, null=True, related_name='ingredients'
    )
    base_unit = models.ForeignKey(
        UnitOfMeasure, on_delete=models.PROTECT, related_name='ingredients'
    )
    # Supplier info stored here for future module — not managed here yet
    supplier_name = models.CharField(max_length=200, blank=True)
    supplier_lead_time_days = models.IntegerField(default=1)
    cost_per_base_unit = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    # Par level — minimum safe quantity in base unit before alerting
    par_level = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    # Reorder quantity suggestion
    reorder_quantity = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.base_unit.abbreviation})'


class FoodCategory(models.Model):
    """Category for menu dishes — e.g., Starters, Main Course, Beverages"""
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Food Categories'

    def __str__(self):
        return self.name


class Product(models.Model):
    """
    A dish / menu item that can be sold.
    Required by financials app (StockExpense references products.product).
    """
    name = models.CharField(max_length=200)
    category = models.ForeignKey(
        FoodCategory, on_delete=models.SET_NULL, null=True, related_name='products'
    )
    description = models.TextField(blank=True)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_available = models.BooleanField(default=True)
    preparation_time_minutes = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class RecipeLine(models.Model):
    """
    One ingredient line in a dish recipe.
    When a dish is marked prepared, these quantities are deducted from stock.
    This is the chef's knowledge captured in the system — 5.3 Recipe-based consumption.
    """
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='recipe_lines')
    ingredient = models.ForeignKey(Ingredient, on_delete=models.PROTECT, related_name='recipe_lines')
    quantity = models.DecimalField(max_digits=12, decimal_places=4)
    unit = models.ForeignKey(UnitOfMeasure, on_delete=models.PROTECT)
    note = models.CharField(max_length=200, blank=True)  # e.g., "finely chopped"

    class Meta:
        unique_together = ['product', 'ingredient']

    def __str__(self):
        return f'{self.product.name} → {self.quantity} {self.unit.abbreviation} {self.ingredient.name}'

    def quantity_in_base_unit(self):
        """Return this line's ingredient quantity converted to the ingredient's base unit."""
        return self.unit.to_base(self.quantity)
```

#### Migrations to seed:
```
0001_initial.py         — create all models above
0002_seed_units.py      — seed kg, g, litre, ml, piece, dozen, case
0003_seed_food_categories.py  — seed Starters, Main Course, Desserts, Beverages, Breads
```

#### API Endpoints:
```
GET    /api/products/ingredients/                  → List all active ingredients (filterable by category, low_stock)
POST   /api/products/ingredients/                  → Admin/Manager/Staff create ingredient
GET    /api/products/ingredients/<id>/             → Detail + current stock balance (from stock app)
PUT    /api/products/ingredients/<id>/             → Update ingredient
GET    /api/products/ingredients/low-stock/        → Ingredients at or below par level with days-remaining estimate
GET    /api/products/ingredients/categories/       → List IngredientCategory
POST   /api/products/ingredients/categories/       → Admin/Manager create category
GET    /api/products/units/                        → List all units of measure
GET    /api/products/menu/                         → List available Products
POST   /api/products/menu/                         → Admin/Manager add product
GET    /api/products/menu/<id>/recipe/             → Get recipe lines for a product
POST   /api/products/menu/<id>/recipe/             → Chef/Manager save recipe lines (replace all)
PATCH  /api/products/menu/<id>/toggle-availability/ → Chef/Manager toggle is_available
```

---

### App 2: `stock` — The Core Ledger (Most Critical — 30% of evaluation score)

**THE CORE RULE:** Stock balance = `SUM of all StockLedger transactions for that ingredient`.  
Never store a running total that can silently go wrong. Every transaction is immutable after creation.

#### Models to create:

```python
# apps/stock/models.py

from django.db import models
from django.conf import settings
from django.db.models import Sum
from decimal import Decimal


class Property(models.Model):
    """
    Hotel property / outlet.
    Stock is isolated per property — one property CANNOT read another's stock.
    A chain manager (admin) can aggregate across all.
    Requirement: 5.3 — property isolation with chain aggregation.
    """
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)  # e.g., "MUM01", "BLR02"
    address = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Properties'
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.code})'


class StockLedger(models.Model):
    """
    THE IMMUTABLE TRANSACTION LEDGER.
    Every stock change — receive, issue, consume, waste, adjust — is one row here.
    Balance = SUM(quantity_in_base_unit) grouped by ingredient and property.
    A negative quantity = stock leaving (issue, consume, waste).
    A positive quantity = stock arriving (receive, adjust-up).
    NEVER delete or update a row. Corrections go through new ADJUSTMENT transactions.
    """

    TRANSACTION_RECEIVE = 'receive'       # Delivery from supplier arrives at store
    TRANSACTION_ISSUE = 'issue'           # Moved from store to kitchen
    TRANSACTION_CONSUME = 'consume'       # Recipe-based auto deduction (dish prepared)
    TRANSACTION_WASTE = 'waste'           # Spoilage / wastage — separate from consume for cost reports
    TRANSACTION_ADJUST_UP = 'adjust_up'   # Manual positive correction (e.g., found extra stock)
    TRANSACTION_ADJUST_DOWN = 'adjust_down'  # Manual negative correction (e.g., discrepancy found)
    TRANSACTION_RETURN = 'return'         # Returned to supplier (partial)

    TRANSACTION_TYPE_CHOICES = [
        (TRANSACTION_RECEIVE, 'Received from Supplier'),
        (TRANSACTION_ISSUE, 'Issued to Kitchen'),
        (TRANSACTION_CONSUME, 'Consumed (Recipe)'),
        (TRANSACTION_WASTE, 'Wastage / Spoilage'),
        (TRANSACTION_ADJUST_UP, 'Adjustment (Increase)'),
        (TRANSACTION_ADJUST_DOWN, 'Adjustment (Decrease)'),
        (TRANSACTION_RETURN, 'Returned to Supplier'),
    ]

    POSITIVE_TYPES = {TRANSACTION_RECEIVE, TRANSACTION_ADJUST_UP}
    NEGATIVE_TYPES = {TRANSACTION_ISSUE, TRANSACTION_CONSUME, TRANSACTION_WASTE,
                      TRANSACTION_ADJUST_DOWN, TRANSACTION_RETURN}

    property = models.ForeignKey(
        Property, on_delete=models.PROTECT, related_name='stock_ledger_entries'
    )
    ingredient = models.ForeignKey(
        'products.Ingredient', on_delete=models.PROTECT, related_name='ledger_entries'
    )
    transaction_type = models.CharField(max_length=20, choices=TRANSACTION_TYPE_CHOICES)
    # quantity_in_base_unit: always stored in the ingredient's base unit (kg, L, pcs)
    # Positive = IN, Negative = OUT. The sign is enforced in save().
    quantity_in_base_unit = models.DecimalField(max_digits=18, decimal_places=6)
    # Original entry as the user typed it (for display)
    quantity_entered = models.DecimalField(max_digits=12, decimal_places=4)
    unit_entered = models.ForeignKey(
        'products.UnitOfMeasure', on_delete=models.PROTECT, related_name='ledger_entries'
    )
    unit_cost = models.DecimalField(max_digits=12, decimal_places=4, default=0)
    total_cost = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    reference = models.CharField(max_length=200, blank=True)  # PO number, issue slip ID, etc.
    note = models.TextField(blank=True)
    is_short_delivery = models.BooleanField(default=False)   # 5.1 — flag partial/short delivery
    expected_quantity = models.DecimalField(
        max_digits=12, decimal_places=4, null=True, blank=True
    )  # For receive: what was ordered (to detect short delivery)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='stock_entries'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    # Link back to order item if this was recipe-based consumption
    order_item = models.ForeignKey(
        'orders.OrderItem', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='stock_deductions'
    )
    # Link to purchase request if this receive came from an approved request
    purchase_request = models.ForeignKey(
        'stock.PurchaseRequest', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='deliveries'
    )

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['property', 'ingredient']),
            models.Index(fields=['transaction_type']),
            models.Index(fields=['created_at']),
        ]

    def save(self, *args, **kwargs):
        """
        Enforce sign convention and compute base unit quantity before saving.
        IN transactions (receive, adjust_up) must be positive.
        OUT transactions (issue, consume, waste, adjust_down, return) must be negative.
        """
        from decimal import Decimal
        # Convert entered quantity to base unit
        base_qty = self.unit_entered.to_base(self.quantity_entered)
        if self.transaction_type in self.NEGATIVE_TYPES:
            self.quantity_in_base_unit = -abs(base_qty)
        else:
            self.quantity_in_base_unit = abs(base_qty)
        # Compute total cost
        self.total_cost = abs(self.quantity_in_base_unit) * Decimal(str(self.unit_cost))
        super().save(*args, **kwargs)

    def __str__(self):
        return f'[{self.transaction_type}] {self.ingredient.name} {self.quantity_in_base_unit} @ {self.property.code}'


class StockBalance(models.Model):
    """
    MATERIALIZED VIEW (read-only cache).
    Updated by a signal after every StockLedger save.
    Never write to this directly — it is always recomputed from StockLedger.
    Used for fast balance queries without scanning the full ledger every time.
    """
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name='balances')
    ingredient = models.ForeignKey(
        'products.Ingredient', on_delete=models.CASCADE, related_name='balances'
    )
    balance_in_base_unit = models.DecimalField(max_digits=18, decimal_places=6, default=0)
    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['property', 'ingredient']

    def __str__(self):
        return f'{self.property.code} | {self.ingredient.name}: {self.balance_in_base_unit}'

    @property
    def is_below_par(self):
        return self.balance_in_base_unit <= self.ingredient.par_level

    @property
    def days_remaining_estimate(self):
        """
        Estimate how many days stock will last at current usage rate (last 7 days).
        Used for smart low-stock alerts: 'chicken runs out before Friday at this rate'.
        """
        from django.utils import timezone
        from datetime import timedelta
        week_ago = timezone.now() - timedelta(days=7)
        consumed_7d = StockLedger.objects.filter(
            property=self.property,
            ingredient=self.ingredient,
            transaction_type__in=[StockLedger.TRANSACTION_CONSUME, StockLedger.TRANSACTION_ISSUE],
            created_at__gte=week_ago,
        ).aggregate(total=Sum('quantity_in_base_unit'))['total'] or 0
        daily_rate = abs(consumed_7d) / 7
        if daily_rate == 0:
            return None
        return float(self.balance_in_base_unit / daily_rate)


class StockMovement(models.Model):
    """
    Alias model for backward compatibility with financials migration.
    The migration references stock.stockmovement — map this to StockLedger.
    """
    ledger_entry = models.OneToOneField(
        StockLedger, on_delete=models.CASCADE, related_name='stock_movement'
    )
    # Expose fields that financials.StockExpense references
    movement_type = models.CharField(max_length=20, default='in')

    class Meta:
        ordering = ['-ledger_entry__created_at']

    def __str__(self):
        return f'Movement: {self.ledger_entry}'


class PurchaseRequest(models.Model):
    """
    5.5 — Purchase request and approval workflow.
    Chef or store keeper raises a request.
    F&B manager approves or adjusts.
    Purchase manager converts to vendor order.
    """
    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_ADJUSTED = 'adjusted'
    STATUS_REJECTED = 'rejected'
    STATUS_ORDERED = 'ordered'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending Approval'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_ADJUSTED, 'Adjusted by Manager'),
        (STATUS_REJECTED, 'Rejected'),
        (STATUS_ORDERED, 'Converted to Order'),
    ]

    property = models.ForeignKey(Property, on_delete=models.PROTECT, related_name='purchase_requests')
    ingredient = models.ForeignKey(
        'products.Ingredient', on_delete=models.PROTECT, related_name='purchase_requests'
    )
    quantity_requested = models.DecimalField(max_digits=12, decimal_places=4)
    unit_requested = models.ForeignKey(
        'products.UnitOfMeasure', on_delete=models.PROTECT, related_name='purchase_requests'
    )
    quantity_approved = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    raised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='raised_requests'
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name='reviewed_requests'
    )
    review_note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'PR#{self.pk} {self.ingredient.name} {self.quantity_requested} [{self.status}]'
```

#### Migrations:
```
0001_initial.py                     — Property, StockLedger, StockBalance, StockMovement, PurchaseRequest
0002_alter_stockmovement_movement_type.py   — Already expected by financials migration
```

#### Signals (`apps/stock/signals.py`):
```python
# After every StockLedger save, recompute StockBalance for that property+ingredient.
# This keeps balance always in sync without a full table scan.
# After StockBalance update, check if balance <= par_level and create/update an alert.

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models import Sum

@receiver(post_save, sender='stock.StockLedger')
def update_stock_balance(sender, instance, **kwargs):
    from stock.models import StockBalance
    balance_sum = StockLedger.objects.filter(
        property=instance.property,
        ingredient=instance.ingredient,
    ).aggregate(total=Sum('quantity_in_base_unit'))['total'] or 0

    StockBalance.objects.update_or_create(
        property=instance.property,
        ingredient=instance.ingredient,
        defaults={'balance_in_base_unit': balance_sum}
    )
```

#### API Endpoints:
```
# Stock Ledger
GET    /api/stock/ledger/                          → List all ledger entries (filterable by property, ingredient, type, date)
POST   /api/stock/ledger/                          → Record any transaction (receive/issue/waste/adjust)
GET    /api/stock/ledger/<id>/                     → Entry detail

# Balances
GET    /api/stock/balances/                        → Current balance per ingredient per property
GET    /api/stock/balances/low-stock/              → Items at or below par level with days_remaining_estimate

# Receive a delivery (Store App — 5.1)
POST   /api/stock/receive/                         → Shortcut: creates RECEIVE ledger entry
                                                   # Body: {property, ingredient, quantity_entered, unit_entered,
                                                   #        unit_cost, reference (PO#), expected_quantity,
                                                   #        is_short_delivery, note}

# Issue to kitchen (Store App — 5.2)
POST   /api/stock/issue/                           → Shortcut: creates ISSUE ledger entry
                                                   # Body: {property, ingredient, quantity_entered, unit_entered, note}

# Wastage / spoilage (5.7)
POST   /api/stock/wastage/                         → Shortcut: creates WASTE ledger entry (distinct from consume)
                                                   # Body: {property, ingredient, quantity_entered, unit_entered,
                                                   #        reason, note}

# Purchase requests (5.5)
GET    /api/stock/purchase-requests/               → List (filterable by status, property)
POST   /api/stock/purchase-requests/               → Chef/Staff raise request
PATCH  /api/stock/purchase-requests/<id>/approve/  → Manager approve or adjust
PATCH  /api/stock/purchase-requests/<id>/reject/   → Manager reject
PATCH  /api/stock/purchase-requests/<id>/order/    → Purchase manager mark as ordered

# Properties (chain view for admin/purchase manager)
GET    /api/stock/properties/                      → List all properties
POST   /api/stock/properties/                      → Admin create property
GET    /api/stock/properties/<id>/summary/         → Property stock summary

# Chain-wide view (admin/purchase manager only)
GET    /api/stock/chain-summary/                   → Consolidated stock view across all properties

# Reconciliation (5.6 — Month-end)
GET    /api/stock/reconciliation/                  → Theoretical vs actual consumption
                                                   # Params: ?property=&start=&end=
                                                   # Returns: {ingredient, theoretical_consumed,
                                                   #           actual_consumed (issue+consume), variance, variance_pct}
```

---

### App 3: `orders` — Kitchen Orders (Required by financials migration)

The financials migration references `orders.bill` and `orders.customerorder` and `orders.orderitem`.  
These must exist with exactly these model names.

```python
# apps/orders/models.py

from django.db import models
from django.conf import settings


class DiningTable(models.Model):
    STATUS_FREE = 'free'
    STATUS_OCCUPIED = 'occupied'
    STATUS_RESERVED = 'reserved'
    STATUS_CHOICES = [
        (STATUS_FREE, 'Free'), (STATUS_OCCUPIED, 'Occupied'), (STATUS_RESERVED, 'Reserved'),
    ]
    table_number = models.IntegerField(unique=True)
    capacity = models.IntegerField(default=4)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_FREE)
    floor = models.IntegerField(default=1)

    def __str__(self): return f'Table {self.table_number}'


class CustomerOrder(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_IN_KITCHEN = 'in_kitchen'
    STATUS_READY = 'ready'
    STATUS_SERVED = 'served'
    STATUS_BILLED = 'billed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'), (STATUS_IN_KITCHEN, 'In Kitchen'),
        (STATUS_READY, 'Ready'), (STATUS_SERVED, 'Served'),
        (STATUS_BILLED, 'Billed'), (STATUS_CANCELLED, 'Cancelled'),
    ]
    table = models.ForeignKey(DiningTable, on_delete=models.PROTECT, related_name='orders')
    waiter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='orders')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    customer_count = models.IntegerField(default=1)
    special_instructions = models.TextField(blank=True)
    property = models.ForeignKey(
        'stock.Property', null=True, blank=True, on_delete=models.SET_NULL, related_name='orders'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self): return f'Order #{self.pk} Table {self.table.table_number}'


class OrderItem(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_PREPARING = 'preparing'
    STATUS_READY = 'ready'
    STATUS_SERVED = 'served'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'), (STATUS_PREPARING, 'Preparing'),
        (STATUS_READY, 'Ready'), (STATUS_SERVED, 'Served'), (STATUS_CANCELLED, 'Cancelled'),
    ]
    order = models.ForeignKey(CustomerOrder, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.PROTECT, related_name='order_items')
    quantity = models.IntegerField(default=1)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    note = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )

    @property
    def subtotal(self):
        return self.unit_price * self.quantity

    def __str__(self): return f'{self.quantity}x {self.product.name}'


class Bill(models.Model):
    PAYMENT_CASH = 'cash'
    PAYMENT_CARD = 'card'
    PAYMENT_UPI = 'upi'
    PAYMENT_CHOICES = [
        (PAYMENT_CASH, 'Cash'), (PAYMENT_CARD, 'Card'), (PAYMENT_UPI, 'UPI'),
    ]
    order = models.OneToOneField(CustomerOrder, on_delete=models.PROTECT, related_name='bill')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_CHOICES)
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    generated_at = models.DateTimeField(auto_now_add=True)
    is_paid = models.BooleanField(default=False)

    def __str__(self): return f'Bill #{self.pk} for Order #{self.order.pk}'
```

#### Signals (`apps/orders/signals.py`):
```python
# When an OrderItem status changes to 'ready' (dish prepared):
# → Trigger recipe-based stock deduction (5.3 Stretch goal)
# For each RecipeLine of the ordered product:
#   Convert recipe quantity to ingredient base unit
#   Create a StockLedger entry with transaction_type=CONSUME
#   Link back via order_item FK

# When a Bill is marked is_paid=True:
# → Create EarningsRecord in financials app (via signal)
```

#### Migrations:
```
0001_initial.py   — All 4 models above (DiningTable, CustomerOrder, OrderItem, Bill)
```

---

### App 4: `financials` — Already Has Models, Complete the Logic

Models are already defined in migration. Now build the remaining files.

#### `apps/financials/models.py`:
```python
# Implement EarningsRecord, StockExpense, DailySummary models
# exactly matching the 0001_initial migration fields — do not deviate.
```

#### `apps/financials/signals.py`:
```python
# Signal 1: When Bill.is_paid becomes True → create EarningsRecord
# Signal 2: When StockLedger transaction_type == 'receive' → create StockExpense

# DailySummary logic:
# At end of each day (or on-demand), aggregate:
#   total_orders = CustomerOrder count for that date
#   total_revenue = SUM(EarningsRecord.total_earned) for that date
#   total_stock_cost = SUM(StockExpense.total_cost) for that date
#   gross_profit = total_revenue - total_stock_cost
#   cash_collection, card_collection, upi_collection = per payment method
```

#### API Endpoints:
```
GET  /api/financials/earnings/                     → Manager: list earnings by date/waiter
GET  /api/financials/stock-expenses/               → Manager: list stock expenses
GET  /api/financials/daily-summary/                → Manager: daily summary list
GET  /api/financials/daily-summary/<date>/         → Manager: one day detail
GET  /api/financials/dashboard/                    → Manager dashboard stats
                                                   # Returns: {
                                                   #   today_revenue, today_orders, today_profit,
                                                   #   food_cost_percentage,
                                                   #   low_stock_count,
                                                   #   pending_purchase_requests,
                                                   #   top_ingredients_by_cost (last 30 days)
                                                   # }
GET  /api/financials/reconciliation/               → Month-end reconciliation view
                                                   # Theoretical (recipe) vs Actual (ledger) consumption
                                                   # Surface variance — without exporting to spreadsheet
```

---

## 🖥️ Frontend — Four Surfaces

### Common Setup

```javascript
// src/api/axiosInstance.js
// Base URL from env, attach Authorization: Bearer <token> to all requests
// On 401 → clear localStorage and redirect to /login

// src/context/AuthContext.jsx
// Store user, role, token in context + localStorage
// Expose: login(), logout(), hasRole(role), isAtLeastManager(), isAtLeastChef()

// src/routes/ProtectedRoute.jsx
// Redirect to /login if not authenticated
// Redirect to /unauthorized if role doesn't match

// src/utils/format.js
// formatCurrency(value) → ₹1,234.50
// formatDate(date) → DD/MM/YYYY
// formatDateTime(date) → DD/MM/YYYY HH:mm
// daysRemainingLabel(days) → "Runs out in 2 days" / "Critical — runs out today"
```

---

### Surface 1: Store App — `/store` (Mobile/Tablet, role: staff/admin)
**User: Kavitha — Store Keeper**  
**Goal: Receive delivery, log issue to kitchen, record wastage — in under 3 minutes on a phone**

```
/store
├── /store/receive         → Receive Delivery screen
│     Large tap targets. Select ingredient → enter quantity → flag short delivery → submit.
│     Show expected vs received. Pre-fill unit from ingredient's default.
│
├── /store/issue           → Issue to Kitchen screen
│     Quick issue slip. Select ingredient → quantity → confirm.
│     Issue slip number auto-generated for audit.
│
├── /store/wastage         → Log Wastage / Spoilage
│     Select ingredient → quantity → reason → confirm.
│     Reason dropdown: Expired, Dropped, Contaminated, Other.
│
├── /store/stock           → Current Stock view
│     List of all ingredients with balance. Color badges: Green=OK, Amber=Near par, Red=Below par.
│     Tap ingredient → full ledger history for that item at this property.
│
└── /store/requests        → My Purchase Requests
      Raise a new request. View status of past requests.
```

**UX Rules for Store App:**
- Designed for one hand on a phone. No tiny text, no small buttons.
- Works in low-connectivity basements/cold rooms — show offline indicator, queue submissions, sync on reconnect.
- Tap to confirm, not form submit — fast flow.

---

### Surface 2: Chef View — `/chef` (Mobile, role: chef/admin)
**User: Ramesh — Head Chef**  
**Goal: Check stock before writing menu, flag low items, see recipe-ingredient links**

```
/chef
├── /chef/stock            → Ingredient stock levels (read-only, live)
│     Filter by category. Search ingredient. See balance + par level + days remaining.
│     "Chicken runs out in 2 days at current rate" — contextual alerts.
│
├── /chef/recipes          → Recipe management
│     View/edit recipes per dish. Add ingredients with quantities and units.
│     "Save recipe" captures Ramesh's knowledge so team can use it without him.
│
├── /chef/flag             → Flag a Low-Stock Need
│     Select ingredient → quantity needed → reason → raises PurchaseRequest.
│     Status shows "Pending / Approved / Ordered".
│
└── /chef/kitchen          → Active Orders (for recipe-based deduction)
      View orders in kitchen. Mark dish as "Prepared" → triggers recipe stock deduction.
```

---

### Surface 3: Manager Dashboard — `/manager` (Web/Phone, role: manager/admin)
**User: Arjun — F&B Manager**  
**Goal: See food-cost % live, drill into variance, approve purchase requests, catch problems before service**

```
/manager
├── /manager/dashboard     → Live overview
│     Cards: Today's Revenue, Food Cost %, Gross Profit, Active Low-Stock Alerts, Pending Requests
│     Chart: Daily food cost % vs revenue (last 14 days)
│     Low stock list with days-remaining estimates
│
├── /manager/requests      → Purchase Request Approval
│     Pending requests table. Approve / Adjust quantity / Reject with note.
│     Shows who raised it and why. One-click approve.
│
├── /manager/costs         → Cost breakdown
│     By category, by ingredient, by date range.
│     Food cost % = (total_stock_cost / total_revenue) × 100 — displayed prominently.
│
└── /manager/reconciliation → Month-end reconciliation (5.6)
      Table: Ingredient | Theoretical consumed (recipe × dishes) | Actual consumed (ledger issues+consume)
      Variance column with % diff. Red-highlight high-variance rows.
      Explainable in-page — no export to spreadsheet needed.
```

---

### Surface 4: Purchase Console — `/purchase` (Web, role: admin)
**User: Meena — Purchase Manager (chain-wide)**  
**Goal: View stock across all properties, consolidate orders, see what's pending**

```
/purchase
├── /purchase/chain-view   → All properties stock summary
│     Table: Property | Ingredient | Balance | Par Level | Status
│     Filter by ingredient across all properties at once.
│     Consolidate: "Total chicken needed across all properties this week"
│
├── /purchase/requests     → All approved purchase requests
│     Filter by property. Mark as "Ordered" to close the loop.
│     Shows quantity approved by manager.
│
└── /purchase/orders       → Consolidated vendor orders
      Group approved requests by ingredient.
      Vendor name + lead time pulled from Ingredient model.
```

---

### Navigation Layout

```javascript
// Role-based sidebar / bottom nav:
// staff → Store App only (/store)
// chef → Chef View only (/chef)
// manager → Manager Dashboard + can see store/chef views read-only
// admin → All four surfaces

// Login page: /login — No sidebar
// After login: redirect based on role:
//   staff → /store
//   chef → /chef
//   manager → /manager/dashboard
//   admin → /manager/dashboard (can switch to any surface)
```

---

## 🔧 Technical Rules Copilot Must Follow

### Backend

```python
# 1. Stock balance is NEVER a stored mutable field.
#    Always compute from StockLedger SUM, cached in StockBalance via signal.

# 2. Unit conversion precision: use Decimal throughout, never float.
#    from decimal import Decimal — always.

# 3. Property isolation:
#    Every StockLedger, StockBalance, PurchaseRequest is scoped to a Property.
#    A non-admin user can only read/write their own property.
#    Admin can query across all (no property filter applied).

# 4. Immutable ledger: never expose DELETE or UPDATE on StockLedger entries.
#    Corrections go via new ADJUST_UP or ADJUST_DOWN entries.

# 5. Short delivery detection (5.1):
#    On receive, if quantity_entered < expected_quantity → set is_short_delivery=True.
#    Surface in API response and on Store App.

# 6. Wastage is a distinct transaction type from consume.
#    Cost reports must show them separately.
#    Reconciliation must distinguish: issued vs consumed vs wasted.

# 7. All permission classes are already in accounts/permissions.py — import from there.
#    Do not redefine them.

# 8. All DRF views use select_related / prefetch_related to avoid N+1 queries.

# 9. Pagination: 20 per page, PageNumberPagination.

# 10. Date filter params: ?start=YYYY-MM-DD&end=YYYY-MM-DD on all list views.
```

### Frontend

```javascript
// 1. Store App is mobile-first. Min tap target: 48px height. Large fonts for quantity inputs.
// 2. Chef View: mobile-first. Fast read, search, single tap to flag.
// 3. Manager / Purchase: desktop layout with sidebar nav.
// 4. All money: ₹ format, 2 decimal places.
// 5. Dates: DD/MM/YYYY display, ISO for API.
// 6. Low-stock: never just say "low" — say "Runs out in ~2 days at current rate."
// 7. Error handling: Axios interceptor catches all 4xx/5xx, shows toast notification.
// 8. Offline indicator on Store App — detect navigator.onLine, show banner.
// 9. No form tags — use div + onClick/onChange (React).
// 10. Tailwind CSS only — no inline styles.
```

---

## ✅ What Success Looks Like (Demo Checklist)

These are exactly what will be demonstrated during evaluation:

1. **Store keeper receives a delivery** in under 3 minutes on mobile. Logs quantities. Flags short delivery. Stock balance updates immediately.
2. **Chef checks stock** for chicken. Sees "Runs out in 2 days." Raises a low-stock purchase request.
3. **F&B manager** sees the request on dashboard, approves it. Also sees today's food cost % and drills into which category is over budget.
4. **Purchase manager** sees the approved request across both properties and consolidates into one order. Marks as ordered.
5. *(Stretch)* **Chef marks a dish as prepared** in kitchen → recipe ingredients auto-deducted from stock ledger.

---

## 📐 Evaluation Weights — Build in This Priority Order

| Priority | Area | Weight | What to nail |
|---|---|---|---|
| 1 | Stock-ledger correctness | 30% | Balance = SUM of ledger. Every transaction explainable. |
| 2 | Data model & multi-tenancy | 25% | UnitConversion in model. Property isolation. Chain aggregation. |
| 3 | Functional coverage | 20% | All 5.1–5.7 flows work end to end. |
| 4 | Code quality | 15% | Clean structure. Sensible separations. Can explain every line. |
| 5 | Reconciliation & variance | 10% | Theoretical vs actual surfaced in UI without export. |

---

## 🚫 Out of Scope — Do Not Build

- Supplier onboarding portal
- Automatic PO emailing to vendors
- Tally / SAP financial integration
- Barcode / RFID scanning (assume manual quantity entry)
- Liquor and beverage compliance module
- Real payment gateway integration (mock payment_method field is enough)

---

## 📁 Full Project Structure

```
backend/
├── apps/
│   ├── accounts/          ✅ LOCKED — do not touch
│   ├── products/          🔲 Build — Ingredient, UnitOfMeasure, FoodCategory, Product, RecipeLine
│   ├── stock/             🔲 Build — Property, StockLedger, StockBalance, StockMovement, PurchaseRequest
│   ├── orders/            🔲 Build — DiningTable, CustomerOrder, OrderItem, Bill
│   └── financials/        🔲 Complete signals, models.py, views.py, serializers.py
├── config/
│   ├── settings.py        ← ensure all 4 new apps are in INSTALLED_APPS
│   ├── urls.py            ← include /api/products/, /api/stock/, /api/orders/, /api/financials/
│   └── wsgi.py
└── manage.py

frontend/
├── src/
│   ├── api/               → axiosInstance.js + endpoint files per app
│   ├── context/           → AuthContext.jsx
│   ├── routes/            → ProtectedRoute.jsx, RoleRoute.jsx
│   ├── utils/             → format.js (currency, date, daysRemainingLabel)
│   ├── pages/
│   │   ├── Login/
│   │   ├── store/         → Receive, Issue, Wastage, StockView, Requests
│   │   ├── chef/          → StockCheck, Recipes, FlagNeed, Kitchen
│   │   ├── manager/       → Dashboard, Requests, Costs, Reconciliation
│   │   └── purchase/      → ChainView, Requests, Orders
│   └── components/        → IngredientCard, LowStockBadge, DaysRemainingLabel,
│                             TransactionForm, ApprovalCard, ReconciliationTable
└── package.json
```

---

## 🔑 Seed Data (Already in `seed_users` command — extend with this)

Create a `seed_stock_data` management command that seeds:
- 1 Property: `{ name: "Grand Hotel Mumbai", code: "MUM01" }`
- Units: kg, g, litre, ml, piece, dozen, case (with conversion factors)
- 10 sample ingredients: Chicken Breast, Tomatoes, Onions, Butter, Cream, Basmati Rice, Paneer, Oil, Salt, Black Pepper
- 5 food categories: Starters, Main Course, Desserts, Beverages, Breads
- 3 sample products with recipe lines: Butter Chicken, Dal Makhani, Paneer Tikka
- Sample stock ledger entries to make balances non-zero for demo

---

*"The goal is not a system that's impressive to demo. It's a system a store keeper would actually use at 6am when a delivery arrives and she's the only person in the building. That's the bar."*
— Terralogic Problem Statement
