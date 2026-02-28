# Archivo: test_stream_sse.py

`py
import requests
import json

def test_query_stream():
    url = "http://127.0.0.1:8080/api/query/stream"
    payload = {"query": "Hola, qué es RAG?"}
    print(f"[*] Testing SSE stream from {url}...")
    try:
        with requests.post(url, json=payload, stream=True, timeout=60) as r:
            r.raise_for_status()
            print("[+] Connection established. Waiting for tokens...")
            for line in r.iter_lines():
                if line:
                    decoded = line.decode('utf-8')
                    if decoded.startswith("data: "):
                        data = json.loads(decoded[6:])
                        if data["type"] == "token":
                            print(data["text"], end="", flush=True)
                        elif data["type"] == "meta":
                            print(f"\n[META] {data}")
                        elif data["type"] == "done":
                            print("\n[DONE]")
                        elif data["type"] == "error":
                            print(f"\n[ERROR] {data['message']}")
    except Exception as e:
        print(f"\n[EXCEPTION] {e}")

if __name__ == "__main__":
    test_query_stream()

`
