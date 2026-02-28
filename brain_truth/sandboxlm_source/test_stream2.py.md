# Archivo: test_stream2.py

`py
"""Test rápido del endpoint /api/query/stream"""
import requests
import json
import sys

print("=== Probando /api/query ===")
try:
    r = requests.post(
        'http://localhost:7860/api/query',
        json={'query': 'hola, cuánto es 2+2?'},
        timeout=120,
    )
    print(f"Status: {r.status_code}")
    data = r.json()
    print(f"Tier: {data.get('tier')}")
    print(f"Answer: {str(data.get('answer',''))[:200]}")
except Exception as e:
    print(f"ERROR: {e}")

print()
print("=== Probando /api/query/stream ===")
try:
    r2 = requests.post(
        'http://localhost:7860/api/query/stream',
        json={'query': 'hola, cuánto es 2+2?'},
        stream=True,
        timeout=120,
    )
    print(f"Status: {r2.status_code}")
    print(f"Content-Type: {r2.headers.get('content-type')}")

    count = 0
    full = ""
    for raw in r2.iter_lines(chunk_size=1):
        if not raw:
            continue
        line = raw.decode('utf-8') if isinstance(raw, bytes) else raw
        if not line.startswith('data: '):
            continue
        evt = json.loads(line[6:])
        t = evt.get('type')
        if t == 'token':
            full += evt.get('text','')
            count += 1
            if count <= 3:
                print(f"  TOKEN #{count}: {repr(evt.get('text','')[:40])}")
        elif t == 'meta':
            print(f"  META: tier={evt.get('tier')} session={evt.get('session_id','')[:8]}")
        elif t == 'done':
            print("  DONE ✅")
            break
        elif t == 'error':
            print(f"  ERROR: {evt.get('message')}")
            break

    print(f"\nTotal tokens: {count}")
    print(f"Total chars:  {len(full)}")
    print(f"Preview: {full[:300]}")
except Exception as e:
    import traceback
    traceback.print_exc()

`
