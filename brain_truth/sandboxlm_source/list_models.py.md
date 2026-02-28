# Archivo: list_models.py

`py
import requests
import json
try:
    r = requests.get("http://127.0.0.1:11434/api/tags")
    models = r.json().get('models', [])
    for m in models:
        print(f"MODEL: {m['name']}")
except Exception as e:
    print(f"ERROR: {e}")

`
