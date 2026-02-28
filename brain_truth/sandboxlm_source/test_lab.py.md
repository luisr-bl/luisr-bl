# Archivo: test_lab.py

`py
import requests
import json

url = "http://127.0.0.1:8080/api/lab/run"
payload = {
    "prompt": "Crea una función en Python que reciba una lista de números y retorne solo los números pares. Además, agrega un bloque de ejecución probando la función. Debe ser un código completamente funcional que imprima el resultado."
}

print("Enviando petición al Laboratorio (esto puede tardar unos segundos mientras DeepSeek-R1 piensa y evalúa su código)...")
try:
    response = requests.post(url, json=payload, timeout=60)
    data = response.json()
    job_id = data.get("job_id")
    if job_id:
        print(f"[*] Experimento encolado. ID de trabajo: {job_id}. Esperando resultados...")
        import time
        while True:
            time.sleep(5)
            status_res = requests.get(f"http://127.0.0.1:8080/api/lab/experiments/{job_id}", timeout=10)
            if status_res.status_code == 200:
                meta = status_res.json()
                if meta.get("status") != "running":
                    print("\n--- Resultado del Experimento ---")
                    print(json.dumps(meta, indent=2, ensure_ascii=False))
                    break
            else:
                print("Error consultando estado.")
                break
    else:
        print("\n--- Respuesta del Servidor ---")
        print(json.dumps(data, indent=2, ensure_ascii=False))
except Exception as e:
    print(f"Error en la petición: {e}")

`
