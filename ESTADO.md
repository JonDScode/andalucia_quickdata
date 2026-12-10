# ESTADO — andalucia_quickdata

> Actualizado el 2026-12-11, al preparar el traslado al ordenador nuevo.

## Qué es
Librería Python de demostración para acceder a datos espaciales (DERA) y estadísticos (SIMA/IECA) de Andalucía. No publicada en PyPI; pensada para estudiantes.

## Cómo arrancarlo
```bash
uv sync --extra dev   # o: uv pip install -e ".[dev]"
uv run python -m ipykernel install --user --name andalucia-quickdata
# notebook: docs/demo_andalucia_quickdata.ipynb
```

## Dónde quedó
Versión demo 0.1 del 1-mar-2026. Al día con GitHub.

Rama actual: `main` · Remoto: `https://github.com/JonDScode/andalucia_quickdata.git`

Últimos commits:
- 2026-03-01 feat: demo version 0.1
- 2026-02-25 first commit

## Pendiente
Nada en curso.

## Al moverlo a otro ordenador
- Dependencias no copiadas (node_modules, .venv…): reinstalarlas con el comando de arriba.
- Variables de entorno: Sin .env.
