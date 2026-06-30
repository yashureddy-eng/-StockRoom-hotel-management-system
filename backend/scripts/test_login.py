import json
import urllib.request

url = 'http://127.0.0.1:8000/api/auth/login/'
creds = {'username':'admin','password':'admin123'}
req = urllib.request.Request(url, data=json.dumps(creds).encode('utf-8'), headers={'Content-Type':'application/json'})
try:
    with urllib.request.urlopen(req) as resp:
        print('Status:', resp.getcode())
        body = resp.read().decode('utf-8')
        print(body)
except Exception as e:
    print('Error:', e)
