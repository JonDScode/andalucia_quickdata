# andalucia-quickdata 🗺️

> **Acceso ágil a datos espaciales y estadísticos de Andalucía en 3 líneas de Python.**

[![PyPI version](https://badge.fury.io/py/andalucia-quickdata.svg)](https://badge.fury.io/py/andalucia-quickdata)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Tests](https://github.com/escuela-digital/andalucia-quickdata/actions/workflows/tests.yml/badge.svg)](https://github.com/escuela-digital/andalucia-quickdata/actions)

Librería Python que simplifica el acceso a:

| Fuente | Qué ofrece |
|--------|-----------|
| **DERA** (Junta de Andalucía) | Mapas vectoriales: municipios, hospitales, colegios, carreteras, parques naturales… |
| **SIMA** (IECA) | Estadísticas tabulares: renta, paro, empresas, vehículos… por municipio |

---

## 🚀 Instalación

### Desde PyPI (usuario final)

```bash
pip install andalucia-quickdata
```

O con `uv` (recomendado, mucho más rápido):

```bash
uv pip install andalucia-quickdata
```

### Dependencias opcionales para mapas interactivos

```bash
pip install folium branca plotly
# o con uv:
uv pip install folium branca plotly
```

---

## ⚡ Uso rápido (3 líneas)

```python
import andalucia_quickdata as aqd

# 1. Obtener el mapa de municipios de Málaga
mapa = aqd.get_map('municipios', provincia='Malaga')

# 2. Obtener datos de renta media del SIMA
stats = aqd.get_stats('renta_media', provincia='Malaga')

# 3. Visualización coroplética interactiva
merged = aqd.merge_geo_stats(mapa, stats)
aqd.plot_choropleth(merged, column='renta_media',
                    title='Renta media por municipio — Málaga')
```

---

## 📦 Módulos

### `geo` — Datos geoespaciales (DERA / WFS)

```python
import andalucia_quickdata as aqd

# Ver todas las capas disponibles
aqd.list_layers()

# Mapa completo de hospitales en Andalucía
hospitales = aqd.get_map('hospitales')

# Centros docentes solo en Sevilla
colegios = aqd.get_map('centros_docentes', provincia='Sevilla')

# Parques Naturales, reproyectado al sistema oficial español
parques = aqd.get_map('parques_naturales', crs='EPSG:25830')

# Metadata de una capa (URL WFS incluida)
aqd.get_layer_info('municipios')
```

**Capas disponibles (muestra):**

| Alias | Descripción |
|-------|-------------|
| `municipios` | Límites municipales (polígonos) |
| `provincias` | Límites provinciales (polígonos) |
| `hospitales` | Hospitales y clínicas (puntos) |
| `centros_salud` | Centros de atención primaria (puntos) |
| `centros_docentes` | Colegios e institutos (puntos) |
| `universidades` | Campus universitarios (puntos) |
| `centros_fp` | Centros de FP (puntos) |
| `parques_naturales` | Parques Naturales de Andalucía (polígonos) |
| `patrimonio` | Bienes de Interés Cultural (puntos) |
| `carreteras` | Red de carreteras (líneas) |

> Ver la lista completa con `aqd.list_layers()`.

---

### `stats` — Estadísticas tabulares (SIMA)

```python
# Ver todos los indicadores
aqd.list_indicators()

# Renta media en todos los municipios de Andalucía
renta = aqd.get_stats('renta_media')

# Tasa de paro en la provincia de Jaén
paro_jaen = aqd.get_stats('tasa_paro', provincia='Jaen')

# Número de empresas, filtrando por municipio y año
empresas = aqd.get_stats('num_empresas', municipio='Málaga', year=2022)
```

**Indicadores disponibles:**

| Indicador | Descripción |
|-----------|-------------|
| `poblacion_total` | Población total (Padrón Municipal) |
| `renta_media` | Renta neta media por persona (€) |
| `tasa_paro` | Tasa de paro registrado (%) |
| `num_empresas` | Número de empresas activas |
| `num_vehiculos` | Parque de vehículos matriculados |
| `superficie_km2` | Superficie municipal (km²) |
| `pib_per_capita` | PIB per cápita (€) |

---

### `viz` — Visualización rápida

```python
# Mapa coroplético interactivo
m = aqd.plot_choropleth(
    merged,
    column='tasa_paro',
    title='Tasa de paro — Sevilla',
    colormap='Blues',
    save_html='mapa_paro_sevilla.html'
)

# Mapa de puntos (hospitales, colegios…)
aqd.plot_points(hospitales, popup_col='nombre', color='#e74c3c')

# Gráfico de barras (Top 20 municipios por renta)
aqd.plot_bar(renta, x='nombre', y='renta_media',
             title='Municipios con mayor renta en Málaga')

# Diagrama de dispersión: renta vs paro
df = renta.merge(paro, on='codigo_ine')
aqd.plot_scatter(df, x='renta_media', y='tasa_paro',
                 label_col='nombre',
                 title='Relación Renta — Paro en Andalucía')
```

---

### `cache` — Smart Cache

La librería guarda automáticamente los datos descargados en `.aqd_cache/`
para evitar llamadas repetidas a la red.

```python
# Ver estado del caché
aqd.cache_info()
# {'path': '.aqd_cache', 'num_entries': 3, 'size_mb': 12.4}

# Limpiar el caché
aqd.clear_cache()

# Desactivar el caché en una llamada concreta
mapa = aqd.get_map('municipios', use_cache=False)
```

---

## 🔗 Flujo completo de análisis

```python
import andalucia_quickdata as aqd

# Datos geográficos
mapa = aqd.get_map('municipios', provincia='Granada')

# Datos estadísticos
renta  = aqd.get_stats('renta_media', provincia='Granada')
paro   = aqd.get_stats('tasa_paro',   provincia='Granada')

# Combinar indicadores
stats_combined = renta.merge(paro, on='codigo_ine', suffixes=('_renta', '_paro'))

# Unir con geometría
geo_stats = aqd.merge_geo_stats(mapa, stats_combined)

# Visualizar
aqd.plot_choropleth(geo_stats, column='renta_media',
                   title='Renta Media — Granada')
aqd.plot_scatter(stats_combined, x='renta_media', y='tasa_paro',
                label_col='nombre_renta',
                title='Renta vs Paro — Municipios de Granada')
```

---

## 🏗️ Estructura del proyecto

```
andalucia_quickdata/
├── pyproject.toml              # Configuración del paquete (PyPI)
├── README.md                   # Esta documentación
├── LICENSE                     # Licencia MIT
├── tests/
│   ├── test_geo.py             # Tests del módulo geo
│   ├── test_stats.py           # Tests del módulo stats
│   └── test_cache.py           # Tests del sistema de caché
└── src/
    └── andalucia_quickdata/
        ├── __init__.py         # API pública de la librería
        ├── constants.py        # URLs, capas DERA, códigos INE
        ├── cache.py            # Smart Cache (GeoPackage + Parquet)
        ├── geo.py              # Módulo WFS (DERA)
        ├── stats.py            # Módulo SIMA (estadísticas)
        ├── viz.py              # Módulo de visualización
        └── data/
            ├── municipios_ine.json       # Diccionario INE → nombre
            └── provincias_metadata.json  # Metadatos provinciales
```

---

## 🧪 Ejecutar los tests

```bash
# Instalar dependencias de desarrollo
pip install -e ".[dev]"
# o con uv (recomendado):
uv pip install -e ".[dev]"

# Ejecutar todos los tests
pytest

# Con cobertura
pytest --cov=andalucia_quickdata --cov-report=html
```

---

## � Desarrollo y prueba local (sin publicar en PyPI)

Esta sección te explica cómo trabajar con la librería en local sin necesidad de subirla a PyPI.

### 1. Clonar el repositorio e instalar `uv`

```bash
# Instalar uv (gestor de entornos y paquetes ultra-rápido)
pip install uv
# o en Windows con PowerShell:
# powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Crear el entorno virtual e instalar el paquete en modo editable

```bash
# Crear entorno virtual con Python 3.11
uv venv .venv --python 3.11

# Activar el entorno (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Instalar el paquete en modo editable + dependencias de desarrollo
uv pip install -e ".[dev]"
```

> **Modo editable (`-e`)**: cualquier cambio que hagas en `src/` se refleja
> al instante, sin necesidad de reinstalar.

### 3. Verificar que todo funciona

```bash
# Comprobar que el paquete importa bien
python -c "import andalucia_quickdata as aqd; print(aqd.__version__)"

# Listar capas disponibles
python -c "import andalucia_quickdata as aqd; print(aqd.list_layers())"

# Ejecutar todos los tests
pytest

# Tests con informe de cobertura HTML (se guarda en htmlcov/)
pytest --cov=andalucia_quickdata --cov-report=html
```

### 4. Instalar desde un directorio local (como si fuera de PyPI)

Si quieres probar cómo la instalaría un usuario final desde el código fuente:

```bash
# Sin modo editable — instala una copia "congelada"
uv pip install ./andalucia_quickdata
# o con pip estándar:
pip install ./andalucia_quickdata
```

### 5. Instalar desde un archivo `.whl` generado localmente

```bash
# Construir la distribución (wheel + sdist)
python -m build
# Se generará en dist/:
#   dist/andalucia_quickdata-0.1.0-py3-none-any.whl
#   dist/andalucia_quickdata-0.1.0.tar.gz

# Instalar el wheel como lo haría cualquier usuario
uv pip install dist/andalucia_quickdata-0.1.0-py3-none-any.whl
# o:
pip install dist/andalucia_quickdata-0.1.0-py3-none-any.whl
```

---

## 📤 Publicar en PyPI

### Requisitos previos

1. Cuenta en [https://pypi.org](https://pypi.org) (y/o en [https://test.pypi.org](https://test.pypi.org) para pruebas).
2. Token de API generado en *Account settings → API tokens*.

### Pasos para publicar

```bash
# 1. Instalar herramientas de build y publicación
uv pip install build twine

# 2. Limpiar builds anteriores
rm -rf dist/ build/ src/*.egg-info

# 3. Construir la distribución
python -m build
# Resultado: dist/andalucia_quickdata-X.Y.Z-py3-none-any.whl
#             dist/andalucia_quickdata-X.Y.Z.tar.gz

# 4. (Opcional) Validar el paquete antes de subir
twine check dist/*

# 5a. Subir a Test PyPI primero (recomendado para la primera vez)
twine upload --repository testpypi dist/*
# Instalar desde Test PyPI para verificar:
pip install --index-url https://test.pypi.org/simple/ andalucia-quickdata

# 5b. Subir a PyPI oficial
twine upload dist/*
# Te pedirá usuario y token (usa __token__ como usuario y el token como contraseña)
```

### Publicar con `uv` directamente

```bash
# uv también puede publicar con:
uv publish dist/*
```

### Consejos antes de publicar

| Checklist | Detalle |
|-----------|---------|
| ✅ Versión actualizada | Edita `version` en `pyproject.toml` |
| ✅ Tests en verde | `pytest` sin errores |
| ✅ `twine check dist/*` | Sin advertencias de metadatos |
| ✅ `CHANGELOG` actualizado | Documenta los cambios |
| ✅ Tag en git | `git tag v0.1.0 && git push --tags` |

---

## 🤝 Contribuir

1. Haz un **fork** del repositorio.
2. Crea una rama: `git checkout -b feature/nueva-capa`.
3. Añade tu capa en `constants.py` (sigue el patrón existente).
4. Escribe un test en `tests/`.
5. Abre un **Pull Request**.

---

## 📄 Licencia

[MIT](LICENSE) — Desarrollado con ❤️ por estudiantes de la Escuela Digital.

---

## 🙏 Fuentes de datos

- [DERA — Junta de Andalucía](https://www.juntadeandalucia.es/institutodeestadisticaycartografia/DERA/)
- [SIMA — IECA](https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/)
- [Portal de Datos Abiertos de Andalucía](https://www.juntadeandalucia.es/datosabiertos/)
- [INE — Instituto Nacional de Estadística](https://www.ine.es/)
