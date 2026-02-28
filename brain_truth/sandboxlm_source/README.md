# Archivo: README.md

`md
# SandboxLM

Bienvenido a **SandboxLM**, el repositorio central de conocimiento validado ("Brain Truth") para los proyectos de Antigravity.

## Descripción
Este proyecto actúa como una memoria a largo plazo para los agentes de IA, almacenando soluciones probadas, patrones de diseño y fragmentos de código reutilizables. Su objetivo es asegurar que el conocimiento no se pierda entre sesiones y que los agentes puedan construir sobre una base sólida.

## Contenido Actual
-   **brain_truth/manifiesto.md**: Principios y guías de contribución.
-   **brain_truth/pro_truth.md**: Módulos y verdades del proyecto *ProScannerPDF* (React Native, Expo, FileSystem).

## Uso
### 1. Iniciar sesión interactiva:
```bash
python main.py
```

### 2. Consulta directa desde CLI:
```bash
python main.py "¿qué es la inteligencia artificial?"
```

### 3. Añadir una nueva fuente de verdad:
```bash
python main.py --add ruta/al/archivo.md
```

### Requisitos
- Ollama instalado y ejecutándose.
- Modelo `qwen2.5-coder:1.5b` (o parecido como `llama3.2:1b`).
- Dependencias: `pip install requests`

`
