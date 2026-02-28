# SandboxLM 🧠
> Tu base de conocimiento personal e Inteligencia Artificial 100% Local y Privada.

SandboxLM es un sistema de **Memoria a Largo Plazo e Investigación Autónoma** impulsado por IA local (vía Ollama). Está diseñado para asimilar documentos masivos, mantener historial de sesiones persistentes y —lo más importante— cuenta con un Agente Autónomo de Laboratorio que experimenta y expande su propio conocimiento sin intervención humana.

Actualmente está en su **versión 4.0**, operando de forma estable en hardware de consumo, pero **buscamos desarrolladores y colaboradores en la comunidad** para escalar computacionalmente este sistema (Soporte para bases de datos vectoriales distribuidas, vLLM, paralelización masiva, etc).

---

## ✨ Características Principales

*   **100% Local y Privado:** Todo el procesamiento (RAG, embeddings, inferencia) ocurre en tu máquina. Nada sale a la nube.
*   **Pipeline RAG de 3 Capas:** 
    1. Búsqueda semántica en documentos locales (FAISS/HNSWlib con numpy batching).
    2. Conocimiento general del modelo (Ollama - DeepSeek R1, Qwen2.5, etc).
    3. Fallback a búsqueda Web en tiempo real.
*   **🔬 Agente de Laboratorio Autónomo:** Evalúa el conocimiento existente, propone ideas e investiga de manera asíncrona, autoevaluando su calidad y generando nuevos documentos Markdown enriquecidos.
*   **Grafo de Relaciones Semánticas:** Entiende las conexiones entre múltiples fuentes construyendo un grafo al que se le inyecta contexto antes de generar respuestas.
*   **Ingestión Multi-formato:** Rastreo automático y segmentación (chunking) de `PDF`, `DOCX`, `TXT`, `MD` y extracción desde URLs y Repositorios.
*   **Frontend Moderno:** Interfaz pulida (Glassmorphism), streaming por Server-Sent Events (SSE), métricas en tiempo real y exportación de historiales de chat a Markdown.

## 🚀 Instalación y Uso

1.  **Clona el repositorio:**
    ```bash
    git clone https://github.com/tu-usuario/sandboxlm.git
    cd sandboxlm
    ```

2.  **Instala los requisitos:**
    Se recomienda Python 3.10+
    ```bash
    pip install -r requirements.txt
    ```

3.  **Inicia Ollama:**
    Asegúrate de tener instalados los modelos de generación y vectorización:
    ```bash
    ollama pull deepseek-r1:8b
    ollama pull nomic-embed-text
    ```

4.  **Ejecuta el servidor:**
    ```bash
    python main.py
    ```
    Visita `http://127.0.0.1:8080` en tu navegador. Puedes arrojar tus carpetas documentales dentro de la ruta `brain_truth/` para que el sistema empiece a indexar en background.

## 🤝 Queremos tu Ayuda (Llamado a la Comunidad)

Actualmente, el límite de este proyecto es el poder de cómputo y la escalabilidad vertical. Invito a desarrolladores experimentados, arquitectos de datos y entusiastas de IA a ayudar a **escalar SandboxLM**:

-   **Motores Vectoriales Distribuidos:** Migrar de FAISS/hnswlib en memoria a Qdrant, ChromaDB, Weaviate o pgvector.
-   **Inferencia Escalada:** Soportar backends como vLLM o TensorRT-LLM.
-   **Agentes de Laboratorio Distribuidos:** Desacoplar el worker de experimentación (usando Redis/Celery) para escalar la generación de conocimiento en clústeres.
-   **Multi-Tenancy / Roles:** Soportar múltiples perfiles locales separados de forma segura.

Si te interesa construir un cerebro local que evolucione por sí solo, **¡Abre un PR (Pull Request) o lanza un Issue aportando tus ideas!** 

## ⚖️ Licencia
Este proyecto está bajo la Licencia MIT. Ver archivo `LICENSE` para más detalles.
