#!/usr/bin/env python
import os
import django
import json

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'stockroom.settings')
django.setup()

from rest_framework.test import APIClient
from django.contrib.auth import get_user_model
from products.models import Ingredient, UnitOfMeasure
from stock.models import Property

client = APIClient()
client.defaults['HTTP_HOST'] = 'localhost'
client.defaults['SERVER_NAME'] = 'localhost'
base = '/api'

def print_resp(resp):
    try:
        data = resp.json()
    except Exception:
        data = resp.content.decode('utf-8')
    print('STATUS:', resp.status_code)
    print('BODY:', json.dumps(data, indent=2) if not isinstance(data, str) else data)
    print('-----')

if __name__ == '__main__':
    print('Running smoke tests...')

    # 1. Login
    login_payload = {'username': 'admin', 'password': 'admin123'}
    resp = client.post(f'{base}/auth/login/', login_payload, format='json')
    print('\nPOST /api/auth/login/')
    print_resp(resp)

    access = None
    try:
        access = resp.json().get('access')
    except Exception:
        pass

    if not access:
        print('Login failed; aborting smoke tests')
        raise SystemExit(1)

    client.credentials(HTTP_AUTHORIZATION=f'Bearer {access}')

    # 2. GET balances
    print('\nGET /api/stock/balances/')
    resp = client.get(f'{base}/stock/balances/')
    print_resp(resp)

    # 3. POST receive - pick an ingredient and unit
    ing = Ingredient.objects.first()
    unit = UnitOfMeasure.objects.first()
    prop = Property.objects.filter(code='MAIN').first()
    if not ing or not unit:
        print('No ingredient or unit found; skipping receive')
    else:
        payload = {
            'property': prop.id if prop else None,
            'ingredient': ing.id,
            'quantity_entered': '5',
            'unit_entered': unit.id,
            'unit_cost': '2.50',
            'reference': 'SMOKE-TEST-RECEIVE',
        }
        print('\nPOST /api/stock/receive/')
        resp = client.post(f'{base}/stock/receive/', payload, format='json')
        print_resp(resp)

    # 4. GET low-stock balances
    print('\nGET /api/stock/balances/low-stock/')
    resp = client.get(f'{base}/stock/balances/low-stock/')
    print_resp(resp)

    # 5. GET ledger
    print('\nGET /api/stock/ledger/')
    resp = client.get(f'{base}/stock/ledger/')
    print_resp(resp)

    print('Smoke tests complete')
