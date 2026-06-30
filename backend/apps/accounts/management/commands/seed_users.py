"""
Django management command to seed default users on startup
Automatically runs if database is empty
"""

from django.core.management.base import BaseCommand
from accounts.models import User, UserProfile
from django.db import IntegrityError


class Command(BaseCommand):
    help = 'Seed default system users if database is empty'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force recreate all default users',
        )

    def handle(self, *args, **options):
        force = options.get('force', False)
        
        # Check if users already exist
        existing_users = User.objects.count()
        
        if existing_users > 0 and not force:
            self.stdout.write(
                self.style.WARNING(
                    f'ℹ️  Database already has {existing_users} users. Use --force to recreate.'
                )
            )
            return
        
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
        
        self.stdout.write("\n" + "="*70)
        self.stdout.write(self.style.SUCCESS("🔐 SEEDING DEFAULT SYSTEM USERS"))
        self.stdout.write("="*70)
        
        created_count = 0
        existing_count = 0
        
        for user_data in default_users:
            # Extract profile fields
            phone = user_data.pop('phone', '')
            department = user_data.pop('department', '')
            password = user_data.pop('password')
            
            # Check if user already exists
            username = user_data['username']
            
            if not force and User.objects.filter(username=username).exists():
                self.stdout.write(f"⏭️  Skipping: {username} (already exists)")
                existing_count += 1
                continue
            
            # Delete if force mode
            if force:
                User.objects.filter(username=username).delete()
            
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
                UserProfile.objects.get_or_create(
                    user=user,
                    defaults={
                        'phone': phone,
                        'department': department,
                    }
                )
                
                role_display = dict(User.ROLE_CHOICES).get(user.role, user.role)
                self.stdout.write(
                    self.style.SUCCESS(
                        f"✅ Created: {username:15} | Role: {role_display:15} | Email: {user.email}"
                    )
                )
                created_count += 1
                
            except IntegrityError as e:
                self.stdout.write(self.style.ERROR(f"❌ Error creating {username}: {str(e)}"))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"❌ Error creating {username}: {str(e)}"))
        
        self.stdout.write("="*70)
        self.stdout.write(self.style.SUCCESS(f"✅ Created: {created_count} users"))
        if existing_count > 0:
            self.stdout.write(self.style.WARNING(f"⏭️  Existing: {existing_count} users"))
        self.stdout.write("="*70 + "\n")
        
        # Display summary
        total_users = User.objects.count()
        self.stdout.write(f"📊 TOTAL USERS IN DATABASE: {total_users}\n")
        
        self.stdout.write("📋 USER ACCOUNTS AVAILABLE:")
        self.stdout.write("-" * 70)
        for user in User.objects.order_by('role', 'username'):
            role_display = dict(User.ROLE_CHOICES).get(user.role, user.role)
            profile_info = ""
            if hasattr(user, 'profile') and user.profile.phone:
                profile_info = f" | Phone: {user.profile.phone}"
            self.stdout.write(
                f"  • {user.username:15} | {user.email:25} | {role_display:15}{profile_info}"
            )
        self.stdout.write("-" * 70 + "\n")
        
        # Print login instructions
        self.stdout.write("🔑 LOGIN INSTRUCTIONS:")
        self.stdout.write("-" * 70)
        self.stdout.write("  Admin:          admin / admin123")
        self.stdout.write("  Manager:        manager / manager123")
        self.stdout.write("  Chef:           chef / chef123")
        self.stdout.write("  Waiter:         waiter / waiter123")
        self.stdout.write("  Kitchen Staff:  kitchen_staff / kitchen123")
        self.stdout.write("  Staff:          staff / staff123")
        self.stdout.write("-" * 70 + "\n")
