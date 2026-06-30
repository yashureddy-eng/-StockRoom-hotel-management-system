from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_ADMIN = 'admin'
    ROLE_MANAGER = 'manager'
    ROLE_CHEF = 'chef'
    ROLE_KITCHEN_STAFF = 'kitchen_staff'
    ROLE_WAITER = 'waiter'
    ROLE_STAFF = 'staff'

    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_MANAGER, 'Manager'),
        (ROLE_CHEF, 'Chef'),
        (ROLE_KITCHEN_STAFF, 'Kitchen Staff'),
        (ROLE_WAITER, 'Waiter'),
        (ROLE_STAFF, 'Staff'),
    ]

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_STAFF)

    class Meta:
        ordering = ['username']

    def __str__(self):
        return f'{self.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    @property
    def is_manager(self):
        return self.role == self.ROLE_MANAGER

    @property
    def is_chef(self):
        return self.role == self.ROLE_CHEF

    @property
    def is_kitchen_staff(self):
        return self.role == self.ROLE_KITCHEN_STAFF

    @property
    def is_waiter(self):
        return self.role == self.ROLE_WAITER

    @property
    def is_staff_member(self):
        return self.role == self.ROLE_STAFF


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True)
    department = models.CharField(max_length=100, blank=True)
    property = models.ForeignKey('stock.Property', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Profile: {self.user.username}'
