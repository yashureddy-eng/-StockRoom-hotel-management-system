from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import KitchenOrderViewSet, MyKitchenOrdersView

router = DefaultRouter()
router.register('kitchen-orders', KitchenOrderViewSet, basename='kitchen-order')

urlpatterns = [
    path('kitchen-orders/my-orders/', MyKitchenOrdersView.as_view(), name='kitchen-my-orders'),
    path('', include(router.urls)),
]
