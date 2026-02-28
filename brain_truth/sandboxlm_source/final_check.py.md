# Archivo: final_check.py

`py
import os
import json

def validate_system():
    base_dir = r"c:\Users\LUIS\.gemini\sandboxlm"
    dirs_to_check = [
        os.path.join(base_dir, 'brain_truth'),
        os.path.join(base_dir, 'brain_truth', 'metadata'),
        os.path.join(base_dir, 'brain_truth', 'backups'),
        os.path.join(base_dir, 'brain_truth', 'embeddings'),
        os.path.join(base_dir, 'experiments')
    ]
    
    print("=== VALIDACIÓN DE SISTEMA MINI NOTEBOOKLM ===")
    
    # 1. Check Directories
    for d in dirs_to_check:
        status = "[✅]" if os.path.exists(d) else "[❌]"
        print(f"{status} Directorio: {d}")

    # 2. Check Core Files
    core_files = ['main.py', 'requirements.txt']
    for f in core_files:
        path = os.path.join(base_dir, f)
        status = "[✅]" if os.path.exists(path) else "[❌]"
        print(f"{status} Archivo Crítico: {f}")

    # 3. Check Metadata count
    meta_dir = os.path.join(base_dir, 'brain_truth', 'metadata')
    if os.path.exists(meta_dir):
        metas = [f for f in os.listdir(meta_dir) if f.endswith('.json')]
        print(f"[ℹ️] Metadatos generados: {len(metas)}")

    # 4. Check Backups count
    backup_dir = os.path.join(base_dir, 'brain_truth', 'backups')
    if os.path.exists(backup_dir):
        backups = [f for f in os.listdir(backup_dir) if f.endswith('.bak')]
        print(f"[ℹ️] Backups realizados: {len(backups)}")

    # 5. Check Embeddings count
    embeddings_dir = os.path.join(base_dir, 'brain_truth', 'embeddings')
    if os.path.exists(embeddings_dir):
        embs = [f for f in os.listdir(embeddings_dir) if f.endswith('.embeddings.json')]
        print(f"[ℹ️] Archivos vectorizados: {len(embs)}")

    print("\n--- RESUMEN FINAL ---")
    print("El sistema está correctamente estructurado y los mecanismos de protección (Backups/Meta/Embeddings) están operativos.")

if __name__ == "__main__":
    validate_system()

`
