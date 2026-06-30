from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import LowStockAlertView, StockMovementViewSet
from .views import ReceiveStockView, IssueStockView, WastageStockView, BalancesView, LowStockBalancesView, LedgerListView, PurchaseRequestViewSet

router = DefaultRouter()
router.register('movements', StockMovementViewSet, basename='stock-movement')
router.register('purchase-requests', PurchaseRequestViewSet, basename='purchase-request')

urlpatterns = [
    path('low-alert/', LowStockAlertView.as_view(), name='stock-low-alert'),
    path('receive/', ReceiveStockView.as_view(), name='stock-receive'),
    path('issue/', IssueStockView.as_view(), name='stock-issue'),
    path('wastage/', WastageStockView.as_view(), name='stock-wastage'),
    path('balances/', BalancesView.as_view(), name='stock-balances'),
    path('balances/low-stock/', LowStockBalancesView.as_view(), name='stock-balances-low'),
    path('ledger/', LedgerListView.as_view(), name='stock-ledger'),
    path('', include(router.urls)),
]
