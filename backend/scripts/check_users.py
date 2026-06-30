import os
import sys
from pathlib import Path
# Ensure project root is on sys.path so Django settings import works
BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
import django
django.setup()
from django.contrib.auth import get_user_model
User = get_user_model()
users = ['admin','manager','chef','waiter','kitchen_staff','staff']
print('Checking users and passwords:')
for u in users:
    try:
        user = User.objects.get(username=u)
        # derive expected password
        if u == 'kitchen_staff':
            expect = 'kitchen123'
        else:
            expect = f"{u}123"
        ok = user.check_password(expect)
        print(f"{u}: exists, hashed_password_set={'yes' if user.password else 'no'}, check_pw_expected={'OK' if ok else 'FAIL'}")
    except User.DoesNotExist:
        print(f"{u}: MISSING")
