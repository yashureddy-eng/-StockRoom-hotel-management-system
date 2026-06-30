from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    BillViewSet,
    CheckStockAPIView,
    CustomerOrderViewSet,
    KitchenActionAPIView,
    KitchenDisplayAPIView,
    ManagerDashboardExtrasAPIView,
    MenuAPIView,
    MenuUnavailableAPIView,
    RecipeViewSet,
    ReviewViewSet,
    TableMergeAPIView,
    TablesAPIView,
    TableDetailAPIView,
)

router = DefaultRouter()
router.register('orders', CustomerOrderViewSet, basename='customer-order')
router.register('bills', BillViewSet, basename='bill')
router.register('reviews', ReviewViewSet, basename='review')
router.register('recipes', RecipeViewSet, basename='recipe')

urlpatterns = [
    path('orders/menu/', MenuAPIView.as_view(), name='menu'),
    path('orders/check-stock/<int:menu_item_id>/', CheckStockAPIView.as_view(), name='check-stock'),
    path('orders/tables/', TablesAPIView.as_view(), name='tables'),
    path('orders/tables/<int:pk>/', TableDetailAPIView.as_view(), name='table-detail'),
    path('orders/kitchen/', KitchenDisplayAPIView.as_view(), name='kitchen-display'),
    path('orders/kitchen/<int:order_id>/<str:action>/', KitchenActionAPIView.as_view(), name='kitchen-action'),
    path('orders/menu/<int:menu_item_id>/unavailable/', MenuUnavailableAPIView.as_view(), name='menu-unavailable'),
    path('orders/tables/merge/', TableMergeAPIView.as_view(), name='table-merge'),
    path('orders/manager-extras/', ManagerDashboardExtrasAPIView.as_view(), name='manager-extras'),
    path('', include(router.urls)),
]
