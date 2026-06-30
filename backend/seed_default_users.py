#!/usr/bin/env python
"""
Seed script to create default system users for testing
Creates: Admin, Manager, Chef, Waiter accounts if they don't exist
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

from accounts.models import User, UserProfile
from django.db import IntegrityError
from stock.models import Property

def create_default_users():
    """Create default system users if they don't exist"""
    
    # Define default users
    default_users = [
        {
            'username': 'admin',
            'email': 'admin@stockroom.local',
            'password': 'admin123',
            'role': User.ROLE_ADMIN,
            'first_name': 'System',
            'last_name': 'Administrator',
            'phone': '9999999999',
            'department': 'Management',
        },
        {
            'username': 'manager',
            'email': 'manager@stockroom.local',
            'password': 'manager123',
            'role': User.ROLE_MANAGER,
            'first_name': 'John',
            'last_name': 'Manager',
            'phone': '9876543210',
            'department': 'Management',
        },
        {
            'username': 'chef',
            'email': 'chef@stockroom.local',
            'password': 'chef123',
            'role': User.ROLE_CHEF,
            'first_name': 'Gordon',
            'last_name': 'Ramsay',
            'phone': '9123456789',
            'department': 'Kitchen',
        },
        {
            'username': 'waiter',
            'email': 'waiter@stockroom.local',
            'password': 'waiter123',
            'role': User.ROLE_WAITER,
            'first_name': 'Sarah',
            'last_name': 'Waiter',
            'phone': '8765432109',
            'department': 'Front of House',
        },
        {
            'username': 'kitchen_staff',
            'email': 'kitchen_staff@stockroom.local',
            'password': 'kitchen123',
            'role': User.ROLE_KITCHEN_STAFF,
            'first_name': 'Alex',
            'last_name': 'Kitchen',
            'phone': '8987654321',
            'department': 'Kitchen',
        },
        {
            'username': 'staff',
            'email': 'staff@stockroom.local',
            'password': 'staff123',
            'role': User.ROLE_STAFF,
            'first_name': 'Mike',
            'last_name': 'Staff',
            'phone': '7654321098',
            'department': 'General',
        },
    ]
    
    print("\n" + "="*70)
    print("🔐 SEEDING DEFAULT SYSTEM USERS")
    print("="*70)
    
    created_count = 0
    existing_count = 0
    
    for user_data in default_users:
        # Extract profile fields
        phone = user_data.pop('phone', '')
        department = user_data.pop('department', '')
        password = user_data.pop('password')
        
        # Check if user already exists
        username = user_data['username']
        if User.objects.filter(username=username).exists():
            print(f"⏭️  Skipping: {username} (already exists)")
            existing_count += 1
            continue
        
        try:
            # Create user
            user = User.objects.create_user(
                username=user_data['username'],
                email=user_data['email'],
                password=password,
                role=user_data['role'],
                first_name=user_data.get('first_name', ''),
                last_name=user_data.get('last_name', ''),
                is_active=True,
            )
            
            # Create user profile
            profile, _ = UserProfile.objects.get_or_create(
                user=user,
                defaults={
                    'phone': phone,
                    'department': department,
                }
            )
            # assign MAIN property to non-admin users if exists
            if user.role != User.ROLE_ADMIN:
                main_prop = Property.objects.filter(code='MAIN').first()
                if main_prop:
                    profile.property = main_prop
                    profile.save()
            
            role_display = dict(User.ROLE_CHOICES).get(user.role, user.role)
            print(f"✅ Created: {username:15} | Role: {role_display:15} | Email: {user.email}")
            created_count += 1
            
        except IntegrityError as e:
            print(f"❌ Error creating {username}: {str(e)}")
        except Exception as e:
            print(f"❌ Error creating {username}: {str(e)}")
    
    print("\n" + "="*70)
    print(f"✅ Created: {created_count} users")
    print(f"⏭️  Existing: {existing_count} users")
    print("="*70 + "\n")
    
    # Display summary
    total_users = User.objects.count()
    print(f"📊 TOTAL USERS IN DATABASE: {total_users}\n")
    
    print("📋 USER ACCOUNTS AVAILABLE:")
    print("-" * 70)
    for user in User.objects.order_by('role', 'username'):
        role_display = dict(User.ROLE_CHOICES).get(user.role, user.role)
        profile_info = f" | Phone: {user.profile.phone}" if hasattr(user, 'profile') and user.profile.phone else ""
        print(f"  • {user.username:15} | {user.email:25} | {role_display:15}{profile_info}")
    print("-" * 70 + "\n")
    
    # Print login instructions
    print("🔑 LOGIN INSTRUCTIONS:")
    print("-" * 70)
    print("  Admin:          admin / admin123")
    print("  Manager:        manager / manager123")
    print("  Chef:           chef / chef123")
    print("  Waiter:         waiter / waiter123")
    print("  Kitchen Staff:  kitchen_staff / kitchen123")
    print("  Staff:          staff / staff123")
    print("-" * 70 + "\n")

if __name__ == '__main__':
    try:
        create_default_users()
        print("✅✅✅ Default users seeded successfully!")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
