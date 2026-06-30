#!/usr/bin/env python
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

print('Running seed_products.py...')
exec(open('seed_products.py').read())
print('Done.')
