# Archivo: test_stream.py

`py
"""Test del endpoint /api/query/stream"""
import requests
import json

try:
    r = requests.post(
        'http://localhost:7860/api/query/stream',
        json={'query': 'hola, cómo estás?'},
        stream=True,
        timeout=180,
    )
    print(f'HTTP Status: {r.status_code}')
    print(f'Content-Type: {r.headers.get("content-type", "?")}')
    print()

    events = []
    for raw_line in r.iter_lines():
        if not raw_line:
            continue
        line = raw_line.decode('utf-8') if isinstance(raw_line, bytes) else raw_line
        if not line.startswith('data: '):
            continue
        evt = json.loads(line[6:])
        events.append(evt)

        etype = evt.get('type', '?')
        if etype == 'token':
            text = evt.get('text', '')
            print(text, end='', flush=True)
        elif etype == 'meta':
            print()
            print(f'\n[META] tier={evt.get("tier")} | session={evt.get("session_id","")[:8]} | sources={len(evt.get("sources",[]))}')
        elif etype == 'done':
            print('[DONE]')
            break
        elif etype == 'error':
            print(f'\n[ERROR] {evt.get("message")}')
            break

    print()
    token_events = [e for e in events if e.get('type') == 'token']
    full_text = ''.join(e.get('text', '') for e in token_events)
    print(f'Total chars recibidos: {len(full_text)}')
    print(f'Total eventos: {len(events)}')

except requests.exceptions.Timeout:
    print('TIMEOUT — el modelo tardó demasiado')
except Exception as e:
    import traceback
    traceback.print_exc()

`
