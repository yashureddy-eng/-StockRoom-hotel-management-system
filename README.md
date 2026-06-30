# StockRoom — Hotel Raw Material Management System

> The goal is not a system that's impressive to demo. It's a system a store keeper would actually use at 6am when a delivery arrives and she's the only person in the building.

StockRoom solves a real, costly problem in hotel kitchens: ingredients get over-ordered, stock expires unnoticed, wastage goes unrecorded, and by month-end nobody can explain why the food-cost percentage is wrong.

This system fixes that with **four connected surfaces** — Store, Chef, Manager, and Purchase Console — all reading and writing to **one immutable, auditable stock ledger**.

---

## 🎯 Core Engineering Principle

Stock balance is **never** stored as a single mutable number.

Balance = `SUM` of an immutable transaction ledger (`receive`, `issue`, `consume`, `waste`, `adjust`). Every balance is explainable and traceable back to a specific transaction, by a specific person, at a specific time.

---

## ✨ Features

- **Live Stock Ledger** — every stock movement recorded as an immutable transaction; balances are computed, not hand-edited.
- **Multi-Property / Chain Aggregation** — each hotel property's stock is isolated; chain-wide roles can view consolidated stock across properties.
- **Role-Based Surfaces**
  - 🧰 **Store App** — receive deliveries, issue to kitchen, log wastage quickly on mobile.
  - 👨‍🍳 **Chef View** — live stock visibility, recipe management, low-stock flagging.
  - 📊 **Manager Dashboard** — food-cost %, purchase approvals, profitability tracking.
  - 🛒 **Purchase Console** — chain-wide stock view, consolidated vendor ordering.
- **Recipe-Based Auto Deduction** — marking a dish prepared automatically deducts its recipe ingredients from the stock ledger.
- **Smart Low-Stock Alerts** — “Chicken runs out in 2 days at current rate,” not just a binary low-stock flag.
- **Purchase Request Workflow** — chef/staff raise → manager approves/adjusts → purchase manager consolidates into vendor orders.
- **Month-End Reconciliation** — theoretical (recipe-based) vs. actual (ledger-based) consumption, with variance surfaced directly in the UI.
- **Offline-Aware Store App** — detects connectivity loss and queues submissions for sync.

---

## 🏗️ Tech Stack

**Backend:** Django · Django REST Framework · MySQL · JWT Authentication
**Frontend:** React · Vite · Tailwind CSS · Axios

---

## 📁 Project Structure

```
stockroom_project/
├── backend/
│   └── apps/
│       ├── accounts/      # Auth, roles, permissions
│       ├── products/      # Ingredients, units of measure, menu items
│       ├── stock/         # Core ledger, balances, purchase requests, properties
│       ├── orders/        # Kitchen orders, recipes, recipe-based deduction
│       └── financials/    # Earnings, stock expenses, daily summaries
└── frontend/
    └── src/
        ├── pages/
        │   ├── store/      # Receive, Issue, Wastage, Stock view
        │   ├── chef/       # Stock check, Recipes, Flag need, Kitchen
        │   ├── manager/    # Dashboard, Requests, Costs, Reconciliation
        │   └── purchase/   # Chain view, Requests, Orders
        └── components/
```

---

## 🚀 Getting Started

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_users
python manage.py seed_stock_data
python manage.py runserver
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

---

## 👤 User Roles

| Role | Persona | Surface |
|------|---------|---------|
| `staff` | Store Keeper | Store App |
| `chef` | Head Chef | Chef View |
| `manager` | F&B Manager | Manager Dashboard |
| `admin` | Purchase Manager | Purchase Console + full access |

---

## 👨‍💻 Author

**Pandillapalli Yaswanth Reddy**

- 📧 [yeswanthreddy547@gmail.com](mailto:yeswanthreddy547@gmail.com)
- 💼 [LinkedIn](https://www.linkedin.com/in/pandillapalli-yaswanth-reddy-0399a1276/)
- 🌐 [portfolio-theta-gules-37.vercel.app](https://portfolio-theta-gules-37.vercel.app/)

---

## 📜 License

Built for the Terralogic Engineering Hiring Build-a-thon.
