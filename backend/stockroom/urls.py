from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('accounts.urls')),
    path('api/', include('products.urls')),
    path('api/stock/', include('stock.urls')),
    path('api/', include('suppliers.urls')),
    path('api/reports/', include('reports.urls')),
    path('api/', include('kitchen.urls')),
    path('api/', include('orders.urls')),
    path('api/financials/', include('financials.urls')),
    path('api/store/', include('store.urls')),
]
