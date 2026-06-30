# StockRoom — Copilot Continuation Prompt
## Resume from where the previous session cut off

---

## 🔴 MOST IMPORTANT: DO NOT BREAK ANYTHING THAT WORKS

The following are **already complete and working** — treat them as **LOCKED**:

| What exists | Status |
|---|---|
| `accounts` app — User model, JWT login, permissions, seed_users | ✅ LOCKED |
| `financials` app — EarningsRecord, StockExpense, DailySummary models + signals + views | ✅ LOCKED |
| `products` app — Category, Product, IngredientCategory, UnitOfMeasure, Ingredient, FoodCategory, RecipeLine models + views + serializers + URLs | ✅ LOCKED |
| `stock` app — Property, StockLedger, StockBalance, StockMovement, PurchaseRequest models + views + serializers + URLs | ✅ LOCKED |
| `orders` app — RestaurantTable, MenuItem, MenuItemIngredient, Recipe, RecipeLine, CustomerOrder, OrderItem, Bill, BillSplit, CustomerReview models + views + URLs | ✅ LOCKED |
| `kitchen` app — KitchenOrder, KitchenOrderItem models + views + URLs | ✅ LOCKED |
| `store` app — DeliveryReceipt, KitchenIssueSlip, PurchaseRequest, ReconciliationLine, ReconciliationPeriod, RecipeConsumptionLog, StockAlertNotification models + views + serializers + services + URLs | ✅ LOCKED |
| `suppliers`, `reports` apps — fully wired | ✅ LOCKED |
| `stockroom/urls.py` — all 10 app URL includes wired | ✅ LOCKED |
| `stockroom/settings.py` — all 8 apps in INSTALLED_APPS | ✅ LOCKED |
| **Frontend — all existing pages** (Dashboard, Products, StockMovements, Suppliers, Reports, FinancialDashboard, Login, Users, WaiterTables, WaiterOrder, WaiterOrders, WaiterBill, ChefKitchen, PendingKitchenOrders, PlaceKitchenOrder, PurchaseRequests, RecipeManagement, StoreReceive, StoreIssue, StoreAlerts, StoreWastage, StoreStock, ManagerTables, Reconciliation) | ✅ LOCKED |
| **Frontend — App.jsx** — all routes including `/chef/flag` already imported and wired | ✅ LOCKED |
| **Frontend — Layout.jsx** — sidebar nav + chef bottom nav (Kitchen / Stock / Recipes / Order) fully wired | ✅ LOCKED |
| **Frontend — api/** — `index.js`, `axios.js`, `authStorage.js`, `store.js`, `orders.js`, `recipes.js`, `financials.js` | ✅ LOCKED |

---

## 📋 WHAT WAS JUST COMPLETED (last session ended here)

The previous session created these three frontend files. They exist and are correct — **do not recreate them**:

### ✅ `frontend/src/pages/ChefFlag.jsx` — DONE
- Chef submits ingredient purchase requests via `storeAPI.createPurchaseRequest()`
- Shows product list with current stock from `productsAPI.list()`
- Lists recent requests with status badges
- Submits as `status: 'pending_fb'` directly to F&B Manager

### ✅ `frontend/src/pages/ChefStockView.jsx` — DONE (upgraded)
- Groups ingredients by storage location (Dry Store, Fridge, Freezer, etc.)
- Search bar + All/Low/OK filter buttons
- Low-stock count badge
- Red highlight on low-stock rows

### ✅ `frontend/src/pages/ChefRecipes.jsx` — DONE (upgraded)
- Uses `productsAPI.list()` for ingredient dropdowns with live stock counts
- Batch-consume logging via `storeAPI.batchRecipeConsume(items)`
- Recent consumption log display
- Removed POS simulation section (cleaner chef UX)

---

## 🔲 WHAT STILL NEEDS TO BE BUILT

Continue in **exactly this order**. Each section is one Copilot task.

---

### TASK 1 — Backend: `store/models.py` — add `request_no` and multi-line purchase request

**Problem:** The frontend `PurchaseRequests.jsx` and `ChefFlag.jsx` reference `req.request_no`, `req.requested_by_name`, `req.lines[].product_name`, and `req.lines[].unit`. The current `store` app's `PurchaseRequest` model structure may not expose these fields through its serializer.

**Check first:** Open `apps/store/serializers.py` and `apps/store/models.py`.

**If `PurchaseRequest` serializer does NOT already include `request_no` and `requested_by_name`:**
Patch `apps/store/serializers.py` → `PurchaseRequestSerializer` to add:
```python
request_no = serializers.SerializerMethodField()
requested_by_name = serializers.CharField(source='created_by.username', read_only=True)

def get_request_no(self, obj):
    return f'PR-{obj.pk:04d}'
```

And `PurchaseRequestLineSerializer` to add:
```python
product_name = serializers.CharField(source='product.name', read_only=True)
unit = serializers.CharField(source='product.unit', read_only=True)
```

**Do not change models or run migrations — only fix the serializer output.**

---

### TASK 2 — Backend: `store` app — `batchRecipeConsume` endpoint

**Problem:** `ChefRecipes.jsx` calls `POST /api/store/recipe-consumption/batch-consume/` with body:
```json
{ "items": [{ "product_id": 3, "quantity": 2 }] }
```

The `store` app uses `Product` (not `Ingredient`) as its ingredient catalog. The `batchRecipeConsume` endpoint must:
1. Accept `product_id` (FK to `products.Product`)
2. For each item, create a `RecipeConsumptionLog` entry and deduct `Product.current_stock`
3. Return `{ "count": N }`

**Check first:** Open `apps/store/views.py` and look for `BatchRecipeConsumeView` or similar. If it already handles `product_id`, it's done. If it uses `menu_item_id`, patch the serializer/view to also accept `product_id` as an alias.

**File to patch (if needed):** `apps/store/serializers.py` → `BatchRecipeConsumeSerializer`:
```python
class BatchConsumeItem(serializers.Serializer):
    product_id = serializers.IntegerField(required=False)
    menu_item_id = serializers.IntegerField(required=False)  # keep backward compat
    quantity = serializers.DecimalField(max_digits=12, decimal_places=3, default=1)
```

---

### TASK 3 — Frontend: `RecipeManagement.jsx` — wire to real `productsAPI.getRecipe` / `updateRecipe`

**Current state:** `RecipeManagement.jsx` imports `recipesAPI` from `api/recipes.js` which hits `/api/recipes/` — but the backend router does not have this path. The correct endpoint is:
- `GET /api/products/{id}/recipe/` → `productsAPI.getRecipe(id)`
- `POST /api/products/{id}/recipe/` → `productsAPI.updateRecipe(id, { lines })`

**Replace** `frontend/src/pages/RecipeManagement.jsx` entirely. The new version should:
- Load products list via `productsAPI.list()` — each product is a "dish"
- Click a product → modal opens showing its recipe lines from `productsAPI.getRecipe(id)`
- Edit recipe lines (ingredient name + quantity + unit dropdowns — use `Product.UNIT_CHOICES`: kg, pcs, litre, dozen, packet, bottle)
- Save via `productsAPI.updateRecipe(id, { lines: [...] })`
- The `RecipeLine` model has: `product` (FK to Product acting as ingredient), `ingredient_name`, `quantity`, `unit`
- Wire `api/index.js` `productsAPI.updateRecipe` to send `{ lines: [{ product, ingredient_name, quantity, unit }] }`

**Serializer expected body for POST /api/products/{id}/recipe/:**
```json
{
  "lines": [
    { "product": 5, "ingredient_name": "Butter", "quantity": "0.100", "unit": "kg" }
  ]
}
```

---

### TASK 4 — Frontend: `ChefKitchen.jsx` — verify it works with real `orders` API

**Current state:** `ChefKitchen.jsx` handles the chef's kitchen display. It should call `ordersAPI` to list active kitchen orders and allow marking dishes as prepared.

**Check:** Open `frontend/src/pages/ChefKitchen.jsx`. Verify it uses `ordersAPI` from `api/orders.js`. If it's using a different import path or calling non-existent endpoints, fix the imports only — do not redesign the component.

**The `orders.js` API file has:**
```javascript
// These already exist in api/orders.js — use them:
ordersAPI.getMenu()          → GET /api/orders/menu/
ordersAPI.listOrders(params) → GET /api/orders/
ordersAPI.updateItemStatus() → PATCH /api/orders/items/{id}/
```

---

### TASK 5 — Frontend: `StoreIssue.jsx` — fix API call

**Current state:** `StoreIssue.jsx` likely calls `storeAPI.createKitchenIssue()` which hits `POST /api/store/kitchen-issues/`. Verify the form submits `{ lines: [{ product, quantity }], notes }` — matching the `KitchenIssueSlipSerializer` expected input.

**If the form sends `product_id` instead of `product`**, patch the submit handler to rename it to `product`.

---

### TASK 6 — Backend + Frontend: `StoreStock.jsx` — `stockAPI.balances()` response shape

**Current state:** `StoreStock.jsx` calls `stockAPI.balances()` which hits `GET /api/stock/balances/`. It expects each item to have:
```json
{
  "property": 1,
  "ingredient": { "id": 1, "name": "Chicken", "par_level": "5.0", "base_unit_name": "kg" },
  "balance_in_base_unit": "12.500",
  "label": "Runs out in 3 days",
  "days_remaining": 3
}
```

**Check** `apps/stock/serializers.py` → `StockBalanceSerializer`. If it doesn't include `label` and `days_remaining`, patch it:
```python
label = serializers.SerializerMethodField()
days_remaining = serializers.SerializerMethodField()

def get_label(self, obj):
    days = obj.days_remaining_estimate
    if days is None:
        return 'OK — no usage data'
    if days < 1:
        return 'Critical — runs out today'
    return f'Runs out in {int(days)} day{"s" if int(days) != 1 else ""}'

def get_days_remaining(self, obj):
    return obj.days_remaining_estimate
```

---

### TASK 7 — Backend: `accounts` app — add `property` to UserProfile

**Problem:** `_get_user_property()` in `stock/views.py` checks `request.user.profile.property`. The migration `0003_userprofile_property.py` already added a `property` field to `UserProfile`. Verify `apps/accounts/models.py` `UserProfile` has:
```python
property = models.ForeignKey('stock.Property', null=True, blank=True, on_delete=models.SET_NULL)
```
If it's already there (migration exists), this is done. If not, **add it to the model only** — the migration file already exists.

---

### TASK 8 — Backend: seed command — `seed_stock_data`

**Create** `apps/accounts/management/commands/seed_stock_data.py` (or a top-level `seed_stock_data.py` in backend/) that:

1. Creates or gets `Property`: `{ name: "Grand Hotel Mumbai", code: "MUM01" }`
2. Creates `UnitOfMeasure` entries: kg (base), g (0.001×kg), litre (base), ml (0.001×litre), piece (base), dozen (12×piece), case (24×piece)
3. Creates `IngredientCategory` entries: Dairy, Meat & Poultry, Vegetables, Grains & Rice, Spices & Condiments
4. Creates 10 `Ingredient` records: Chicken Breast (kg), Tomatoes (kg), Onions (kg), Butter (kg), Fresh Cream (litre), Basmati Rice (kg), Paneer (kg), Cooking Oil (litre), Salt (kg), Black Pepper (kg)
5. Creates `StockLedger` RECEIVE entries for each ingredient (so `StockBalance` gets populated via signal)
6. Assigns all staff/chef users to MUM01 property via `UserProfile.property`

**Note:** The `StockBalance` is auto-updated by signal after each `StockLedger` save — do not set it manually.

---

### TASK 9 — Frontend: Days-remaining label in `ChefStockView.jsx`

**The `ChefStockView.jsx` currently shows `p.current_stock`** from `productsAPI.list()` which is the `Product` model stock. The spec requires showing "Runs out in N days" from `stockAPI.balances()`.

**Update `ChefStockView.jsx`** to also fetch `stockAPI.balancesLow()` and merge the days-remaining data with the products list:
- Match by ingredient/product name (or keep separate — show the `StockBalance.days_remaining_estimate` if available alongside the Product stock)
- Show: `"🐔 Chicken — 12 kg — Runs out in 2 days"` instead of just quantity

This requires calling both `productsAPI.list()` and `stockAPI.balances()` in parallel, then merging by matching `product.name` to `balance.ingredient.name`.

---

### TASK 10 — Frontend: Final wiring check — `main.jsx` and `AuthProvider`

**Verify** `frontend/src/main.jsx` wraps `<App />` with both `<BrowserRouter>` and `<AuthProvider>`. It should look like:
```jsx
import { BrowserRouter } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';

ReactDOM.createRoot(document.getElementById('root')).render(
  <BrowserRouter>
    <AuthProvider>
      <App />
    </AuthProvider>
  </BrowserRouter>
);
```
If it already does this, skip.

---

## 🗂️ KEY ARCHITECTURE FACTS (don't misread the codebase)

| Fact | Detail |
|---|---|
| **The `Product` model** (in `products` app) is the **ingredient/raw material catalog** — not a menu dish. It has `current_stock`, `unit`, `par_level`, `storage_location`, `is_low_stock`. |
| **The `MenuItem` model** (in `orders` app) is the **menu dish** — what gets ordered by waiters. It has `category`, `price`, `is_veg`, `preparation_time`. |
| **The `store` app** has its own `PurchaseRequest` model (separate from `stock.PurchaseRequest`) — the frontend exclusively uses the `store` app's endpoints at `/api/store/purchase-requests/`. |
| **Recipe lines** in the `orders` app link `RecipeLine.product` → `products.Product` (ingredient). The `products` app also has its own `RecipeLine` model linking `products.Product` (dish) → `products.Ingredient`. These are different models. |
| **Stock balance** for the `Product` model is `Product.current_stock` (updated by `StockMovement` signals). The `StockBalance` model (in `stock` app) tracks `Ingredient` balances from the full ledger. Both exist in parallel. |
| **Auth token** is Bearer JWT stored in localStorage. Axios interceptor in `api/axios.js` attaches it automatically. |
| **Chef bottom nav** has 4 tabs: Kitchen (`/chef/kitchen`), Stock (`/chef/stock`), Recipes (`/chef/recipes`), Order (`/chef/flag`). All 4 routes exist in `App.jsx`. |
| **Backend URL pattern:** `stockroom/urls.py` mounts: `/api/auth/`, `/api/` (products), `/api/stock/`, `/api/` (suppliers), `/api/reports/`, `/api/` (kitchen), `/api/` (orders), `/api/financials/`, `/api/store/`. |

---

## 🔑 COMPLETE API MAP (frontend → backend)

```
productsAPI.list()                    → GET  /api/products/
productsAPI.getRecipe(id)             → GET  /api/products/{id}/recipe/
productsAPI.updateRecipe(id, data)    → POST /api/products/{id}/recipe/

stockAPI.balances()                   → GET  /api/stock/balances/
stockAPI.balancesLow()                → GET  /api/stock/balances/low-stock/
stockAPI.movements(params)            → GET  /api/stock/movements/
stockAPI.receive(data)                → POST /api/stock/receive/
stockAPI.issue(data)                  → POST /api/stock/issue/
stockAPI.wastage(data)                → POST /api/stock/wastage/
stockAPI.purchaseRequests(params)     → GET  /api/stock/purchase-requests/
stockAPI.createPurchaseRequest(data)  → POST /api/stock/purchase-requests/

storeAPI.receiveDelivery(data)        → POST /api/store/deliveries/
storeAPI.createKitchenIssue(data)     → POST /api/store/kitchen-issues/
storeAPI.batchRecipeConsume(items)    → POST /api/store/recipe-consumption/batch-consume/
storeAPI.listRecipeLogs()             → GET  /api/store/recipe-consumption/
storeAPI.recordWastage(data)          → POST /api/store/wastage/
storeAPI.getAlerts()                  → GET  /api/store/alerts/
storeAPI.listPurchaseRequests(params) → GET  /api/store/purchase-requests/
storeAPI.createPurchaseRequest(data)  → POST /api/store/purchase-requests/
storeAPI.submitPurchaseRequest(id)    → POST /api/store/purchase-requests/{id}/submit/
storeAPI.approvePurchaseRequest(id,d) → POST /api/store/purchase-requests/{id}/approve-fb/
storeAPI.rejectPurchaseRequest(id,n)  → POST /api/store/purchase-requests/{id}/reject/
storeAPI.getReconciliation(y, m)      → GET  /api/store/reconciliation/
storeAPI.generateReconciliation(y, m) → POST /api/store/reconciliation/

ordersAPI.getMenu()                   → GET  /api/orders/menu/  (returns veg/non_veg/beverages sections)
ordersAPI.listOrders(params)          → GET  /api/orders/
kitchenAPI.listOrders(params)         → GET  /api/kitchen-orders/
kitchenAPI.approve(id, data)          → PATCH /api/kitchen-orders/{id}/approve/
kitchenAPI.reject(id)                 → PATCH /api/kitchen-orders/{id}/reject/

financialsAPI.*                       → GET  /api/financials/...
suppliersAPI.*                        → /api/suppliers/, /api/purchase-orders/
reportsAPI.*                          → /api/reports/...
authAPI.*                             → /api/auth/...
```

---

## ✅ DEMO CHECKLIST — these flows must work end-to-end

1. **Store keeper (staff)** logs in → lands on `/store/receive` → receives a delivery → stock balance updates
2. **Chef (chef)** logs in → sees bottom nav Kitchen / Stock / Recipes / Order → checks `/chef/stock` → sees ingredient balances with "Runs out in N days" → taps Order tab → raises a purchase request
3. **F&B Manager (manager)** logs in → sees Dashboard with food cost % → goes to Purchase Requests → approves the chef's request
4. **Admin** logs in → Dashboard → can navigate all sections including User Management
5. **Waiter (waiter)** logs in → lands on `/waiter/tables` → places order → views bill

---

## 🚫 DO NOT

- Do not remove or rename any existing model, serializer, view, or URL
- Do not re-run or recreate migrations that already exist
- Do not add Redux or any new state management library
- Do not add `<form>` HTML elements — use div + onClick/onChange
- Do not touch `accounts` app models or permissions
- Do not change `stockroom/settings.py` or `stockroom/urls.py` — they are already complete
- Do not recreate `ChefFlag.jsx`, `ChefStockView.jsx`, or `ChefRecipes.jsx` — they were just created and are correct

---

*Start with TASK 1. Complete each task, verify the file was patched correctly, then move to the next.*
