from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    DeliveryReceiptViewSet,
    KitchenIssueViewSet,
    POSWebhookView,
    PurchaseRequestViewSet,
    RecipeConsumptionViewSet,
    ReconciliationView,
    StockAlertView,
    WastageView,
)

router = DefaultRouter()
router.register('deliveries', DeliveryReceiptViewSet, basename='delivery')
router.register('kitchen-issues', KitchenIssueViewSet, basename='kitchen-issue')
router.register('recipe-consumption', RecipeConsumptionViewSet, basename='recipe-consumption')
router.register('purchase-requests', PurchaseRequestViewSet, basename='purchase-request')

urlpatterns = [
    path('wastage/', WastageView.as_view(), name='wastage'),
    path('pos/webhook/', POSWebhookView.as_view(), name='pos-webhook'),
    path('alerts/', StockAlertView.as_view(), name='stock-alerts'),
    path('alerts/acknowledge/', StockAlertView.as_view(), name='stock-alerts-ack'),
    path('reconciliation/', ReconciliationView.as_view(), name='reconciliation'),
    path('', include(router.urls)),
]
