from django.contrib.auth import get_user_model

User = get_user_model()

users = [
    {
        'username': 'waiter1',
        'email': 'waiter1@hotel.com',
        'password': 'waiter@123',
        'role': 'waiter',
        'first_name': 'Ravi',
        'last_name': 'Kumar',
    },
    {
        'username': 'waiter2',
        'email': 'waiter2@hotel.com',
        'password': 'waiter@123',
        'role': 'waiter',
        'first_name': 'Suresh',
        'last_name': 'Kumar',
    },
    {
        'username': 'chef1',
        'email': 'chef1@hotel.com',
        'password': 'chef@123',
        'role': 'chef',
        'first_name': 'Master Chef',
    },
    {
        'username': 'kitchen1',
        'email': 'kitchen1@hotel.com',
        'password': 'kitchen@123',
        'role': 'kitchen_staff',
        'first_name': 'Kitchen Staff',
    },
]

for u in users:
    password = u.pop('password')
    if not User.objects.filter(username=u['username']).exists():
        user = User.objects.create_user(password=password, **u)
        from accounts.models import UserProfile
        UserProfile.objects.get_or_create(user=user)
        print(f"Created: {u['username']} ({u['role']})")
    else:
        existing = User.objects.get(username=u['username'])
        existing.role = u['role']
        existing.set_password(password)
        existing.save()
        print(f"Updated: {u['username']} ({u['role']})")

waiter = User.objects.get(username='waiter1')
print(f"Username: {waiter.username}")
print(f"Role: {waiter.role}")
print(f"Is waiter: {waiter.role == 'waiter'}")
print('Done!')
