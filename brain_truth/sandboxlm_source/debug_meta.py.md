# Archivo: debug_meta.py

`py
import os

BRAIN_TRUTH_DIR = r"c:\Users\LUIS\.gemini\sandboxlm\brain_truth"
METADATA_DIR = os.path.join(BRAIN_TRUTH_DIR, 'metadata')

files = [f for f in os.listdir(BRAIN_TRUTH_DIR) if f.endswith(".md")]
print(f"Archivos encontrados: {files}")

for filename in files:
    meta_path = os.path.join(METADATA_DIR, f"{filename}.json")
    print(f"Archivo: {filename}")
    print(f"Meta path: {meta_path}")
    print(f"Existe meta: {os.path.exists(meta_path)}")

`
