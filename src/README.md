# Directorio de Código Fuente de la Aplicación (src/)

Este directorio está destinado para alojar el código fuente de tu aplicación Python (FastAPI, Django, Flask, Celery, etc.).

### Modos de Uso:
1. **Clonación Directa / CI/CD:**  
   Tu tubería de despliegue o comando de clonación debe descargar el repositorio de tu aplicación dentro de esta carpeta `src/`.
2. **Dependencias:**  
   Si incluyes un `requirements.txt` o `pyproject.toml` en `src/`, el contenedor instalará automáticamente tus dependencias en un entorno virtual aislado.
3. **Punto de Entrada:**  
   Configura la variable `PYTHON_ENTRYPOINT` en tu `.env` (ej. `uvicorn main:app --host 0.0.0.0 --port 8000` o `python main.py`).
