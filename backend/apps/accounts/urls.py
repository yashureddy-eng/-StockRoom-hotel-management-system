from django.urls import path

from .views import AdminUserCreateView, LoginView, RegisterView, UserListView

urlpatterns = [
    path('register/', RegisterView.as_view(), name='auth-register'),
    path('login/', LoginView.as_view(), name='auth-login'),
    path('users/', UserListView.as_view(), name='auth-users-list'),
    path('users/create/', AdminUserCreateView.as_view(), name='auth-users-create'),
]
