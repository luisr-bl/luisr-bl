# Verdad sobre SandboxLM (El Agente)

SandboxLM es un ecosistema de gestión de conocimiento local y un agente de IA de nivel avanzado especializado en la recuperación de información validada (RAG - Retrieval-Augmented Generation) con razonamiento crítico e infraestructura de protección de datos.

## Arquitectura Técnica (Súper Cerebro)
- **Motor de Inferencia:** Ollama (Local).
- **Modelo Principal (Cerebro):** `qwen2.5-coder:1.5b` (Lógica y Código).
- **Modelo de Embeddings:** `nomic-embed-text` (Vectores de 768d).
- **Estructura de Datos Híbrida:** 
  - `brain_truth/`: Documentos validados (Markdown).
  - `brain_truth/metadata/`: Metadatos JSON generados por IA (Resumen, Tags, Confianza).
  - `brain_truth/backups/`: Respaldos automáticos con marca de tiempo de cada fuente de verdad.
  - `experiments/`: Laboratorio aislado con scripts `.py` y sus respectivos archivos `.log`.
- **Codificación:** Optimizado para terminales Windows mediante forzado de salida UTF-8.

## Propósito y Misión
Actuar como la **Fuente Única de Verdad (Single Source of Truth)** para LUIS y los agentes de Antigravity, garantizando que el conocimiento no se pierda y sea recuperable con precisión científica.

## Capacidades del Cerebro v4.0
1. **Memoria y Contexto:** Ventana adaptativa de 5000 caracteres y memoria de las últimas 3 interacciones.
2. **Modo Investigador:** Capacidad de sintetizar múltiples documentos simultáneamente, identificando contradicciones o complementos entre fuentes.
3. **Validación Experimental:** Propone y guarda experimentos científicos en un entorno aislado para verificar teorías lógicas.
4. **Auto-Auditoría de Citas:** Obligación interna de verificar cada afirmación contra el contexto y citar el archivo fuente.
5. **Ingesta Inteligente de Metadatos:** Filtra automáticamente el "ruido" de webs (menús, banners) para extraer solo la esencia del contenido.
6. **Modo de Estudio (Quiz):** Generación de evaluaciones de opción múltiple basadas exclusivamente en documentos locales.

## Comandos Principales (CLI)
- **Interactivo:** `python main.py`
- **Consulta con Citas:** `python main.py "<pregunta>"`
- **Agregar Conocimiento:** `python main.py --add <archivo>`
- **Web Scraping:** `python main.py --url <https://url.com>`
- **Generar Quiz:** `python main.py --quiz <documento.md>`

---
*Documento autogenerado para preservar la esencia del sistema dentro de su propia memoria.*
*Última actualización: 22 de febrero de 2026 (Estado: Evolución 4.0 - El Cerebro Investigador).*
