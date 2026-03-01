# andalucia-quickdata 🗺️

> **Acceso ágil a datos espaciales y estadísticos de Andalucía en 3 líneas de Python.**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## ¿Qué es este proyecto?

`andalucia-quickdata` es una librería Python que simplifica el acceso a datos geográficos y estadísticos públicos de Andalucía. Con una sola llamada puedes descargar un mapa de municipios, obtener estadísticas del SIMA y generar una visualización interactiva, sin necesidad de conocer los detalles técnicos de los servicios WFS o el scraping de fichas HTML.

Combina dos fuentes de datos oficiales de la Junta de Andalucía:

| Fuente | Qué ofrece |
|--------|-----------|
| **DERA** (Junta de Andalucía) | Mapas vectoriales WFS: municipios, hospitales, colegios, carreteras, parques naturales… |
| **SIMA** (IECA) | Estadísticas tabulares por municipio: población, paro, empresas, superficie… |

## Estado del proyecto — ⚠️ No publicado en PyPI

**Esta librería no está en PyPI.** Es un proyecto de demostración creado como punto de partida para que estudiantes lo entiendan, amplíen y publiquen por su cuenta.

Para probarlo en local, el repositorio incluye un notebook interactivo en `docs/demo_andalucia_quickdata.ipynb` que cubre todos los módulos con ejemplos reales y fallbacks offline para cuando los servicios de la Junta no estén disponibles. Es el punto de entrada recomendado tanto para el mentor como para los estudiantes.

> **Flujo habitual:** clonas el repo → instalas en modo editable (`uv pip install -e ".[dev]"`) → abres el notebook en VS Code con el kernel `Python (andalucia-quickdata)` → ejecutas celda a celda.  
> No es necesario publicar nada ni tener conexión permanente a internet.

---

## 🚀 Instalación

### En local (modo editable — recomendado para desarrollo)

```powershell
# Desde la raíz del proyecto
uv pip install -e ".[dev]"


# Registrar el entorno como kernel de Jupyter
uv run python -m ipykernel install --user --name andalucia-quickdata --display-name "Python (andalucia-quickdata)"
```

### En Google Colab

```python
# Sube el ZIP del proyecto a Colab y ejecuta:
import zipfile, subprocess, sys
with zipfile.ZipFile("/content/andalucia_quickdata.zip", "r") as z:
    z.extractall("/content/")
subprocess.run([sys.executable, "-m", "pip", "install", "-q",
                "/content/andalucia_quickdata"], check=True)
```

---

## ⚡ Uso rápido (3 líneas)

```python
import andalucia_quickdata as aqd

# 1. Mapa de municipios de Málaga (datos WFS del IECA)
mapa = aqd.get_map('municipios', provincia='Malaga')

# 2. Estadísticas de población del SIMA
stats = aqd.get_stats('poblacion_total', provincia='Malaga')

# 3. Mapa coroplético interactivo
merged = aqd.merge_geo_stats(mapa, stats)
aqd.plot_choropleth(merged, column='poblacion_total',
                    title='Población por municipio — Málaga')
```

---

## 📦 Módulos

### `geo` — Datos geoespaciales (DERA / WFS)

Descarga capas vectoriales del **GeoServer del IECA** mediante el protocolo WFS 2.0.

```python
import andalucia_quickdata as aqd

# Ver todas las capas disponibles
aqd.list_layers()

# Mapa completo de hospitales en Andalucía
hospitales = aqd.get_map('hospitales')

# Centros docentes solo en Sevilla
colegios = aqd.get_map('centros_docentes', provincia='Sevilla')

# Parques Naturales reproyectados al sistema oficial español
parques = aqd.get_map('parques_naturales', crs='EPSG:25830')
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
| `parques_naturales` | Parques Naturales de Andalucía (polígonos) |
| `patrimonio` | Bienes de Interés Cultural (puntos) |
| `carreteras` | Red de carreteras (líneas) |
| `aeropuertos` | Aeropuertos y aeródromos (puntos) |

> Ver la lista completa con `aqd.list_layers()`.

---

### `stats` — Estadísticas tabulares (SIMA)

Extrae datos de las **fichas HTML municipales del SIMA**:

```
https://…/sima/ficha.htm?mun=29060   ← Málaga capital
https://…/sima/ficha.htm?mun=41091   ← Sevilla capital
```

> ⚠️ **Nota técnica:** los CSV masivos del SIMA (`/sima/datos/*.csv`) fueron retirados en 2024.  
> La librería raspa las fichas HTML individuales para extraer los datos.  
> Para una provincia completa (~100 municipios) tarda aproximadamente 20 s.  
> Los resultados se almacenan en caché automáticamente durante 24 h.

```python
# Ver todos los indicadores
aqd.list_indicators()

# Población total en todos los municipios de Málaga
poblacion = aqd.get_stats('poblacion_total', provincia='Malaga')

# Paro registrado en Sevilla
paro = aqd.get_stats('paro_registrado', provincia='Sevilla')

# Número de empresas, filtrando por municipio
empresas = aqd.get_stats('num_empresas', municipio='Granada')
```

**Indicadores disponibles:**

| Indicador | Columna resultado | Descripción |
|-----------|-------------------|-------------|
| `poblacion_total` | `poblacion_total` | Población total (Padrón 2025) |
| `superficie_km2` | `superficie_km2` | Extensión superficial (km²) |
| `num_extranjeros` | `num_extranjeros` | Número de extranjeros residentes |
| `num_empresas` | `num_empresas` | Total de establecimientos empresariales |
| `paro_registrado` | `paro_registrado` | Paro registrado (nº de personas) |
| `renta_media` | `renta_media` | Renta neta media por persona (€) |
| `centros_primaria` | `centros_primaria` | Centros de Primaria (número) |
| `centros_salud_n` | `centros_salud_n` | Centros de salud (número) |

> El DataFrame devuelto contiene **todas** las columnas disponibles en la ficha SIMA,
> no solo el indicador solicitado.

---

### `viz` — Visualización rápida

```python
# Mapa coroplético interactivo
m = aqd.plot_choropleth(
    merged,
    column='paro_registrado',
    title='Paro registrado — Sevilla',
    colormap='YlOrRd',
    save_html='mapa_paro_sevilla.html'
)

# Mapa de puntos (hospitales, colegios…)
aqd.plot_points(hospitales, popup_col='nombre', color='#e74c3c')

# Gráfico de barras
aqd.plot_bar(poblacion, x='nombre', y='poblacion_total',
             title='Top municipios por población — Málaga')

# Diagrama de dispersión con línea de tendencia
merged_stats = poblacion.merge(paro, on='codigo_ine')
aqd.plot_scatter(merged_stats, x='poblacion_total', y='paro_registrado',
                 label_col='nombre',
                 title='Población vs Paro — Andalucía')
```

---

### `cache` — Smart Cache

Los datos descargados se guardan automáticamente en `.aqd_cache/` (24 h de validez).

```python
# Ver estado del caché
aqd.cache_info()
# {'path': '.aqd_cache', 'num_entries': 3, 'size_mb': 2.1}

# Limpiar el caché
aqd.clear_cache()

# Desactivar el caché en una llamada concreta
mapa = aqd.get_map('municipios', use_cache=False)
stats = aqd.get_stats('poblacion_total', provincia='Malaga', use_cache=False)
```

---

## 🔗 Flujo completo de análisis

```python
import andalucia_quickdata as aqd

# Datos geográficos
mapa = aqd.get_map('municipios', provincia='Granada')

# Datos estadísticos del SIMA
poblacion = aqd.get_stats('poblacion_total', provincia='Granada')
paro      = aqd.get_stats('paro_registrado', provincia='Granada')

# Combinar indicadores
stats = poblacion.merge(paro[['codigo_ine','paro_registrado']], on='codigo_ine')

# Unir con geometría
geo_stats = aqd.merge_geo_stats(mapa, stats)

# Visualizar
aqd.plot_choropleth(geo_stats, column='poblacion_total',
                    title='Población — Granada')
aqd.plot_scatter(stats, x='poblacion_total', y='paro_registrado',
                 label_col='nombre',
                 title='Población vs Paro — Municipios de Granada')
```

---

## 🏗️ Estructura del proyecto

```
andalucia_quickdata/
├── pyproject.toml              # Configuración del paquete
├── README.md                   # Esta documentación
├── LICENSE                     # Licencia MIT
├── tests/
│   ├── test_geo.py             # Tests del módulo geo
│   ├── test_stats.py           # Tests del módulo stats
│   └── test_cache.py           # Tests del sistema de caché
└── src/
    └── andalucia_quickdata/
        ├── __init__.py         # API pública de la librería
        ├── constants.py        # URLs, capas DERA, indicadores SIMA, códigos INE
        ├── cache.py            # Smart Cache (GeoPackage + Parquet, 24 h)
        ├── geo.py              # Módulo WFS — descarga capas DERA
        ├── stats.py            # Módulo SIMA — scraping fichas HTML municipales
        ├── viz.py              # Módulo de visualización (Folium + Plotly)
        └── data/
            ├── municipios_ine.json       # Diccionario INE → nombre (offline)
            └── provincias_metadata.json  # Metadatos provinciales
```

---

## 🧪 Ejecutar los tests

```powershell
# Todos los tests
uv run pytest

# Con cobertura
uv run pytest --cov=andalucia_quickdata --cov-report=term-missing

# Un módulo concreto
uv run pytest tests/test_geo.py -v
```

Los tests usan **mocks** (`unittest.mock`) para no hacer peticiones reales a internet.

---

## 🛠️ Desarrollo local (sin publicar en PyPI)

### 1. Instalar `uv`

```powershell
# Windows PowerShell
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2. Crear entorno e instalar en modo editable

```powershell
uv venv                        # crea .venv en la raíz del proyecto
uv pip install -e ".[dev]"     # paquete + dependencias de desarrollo
uv pip install jupyter ipykernel

# Registrar kernel de Jupyter
uv run python -m ipykernel install --user --name andalucia-quickdata --display-name "Python (andalucia-quickdata)"
```

### 3. Verificar instalación

```powershell
uv run python -c "import andalucia_quickdata as aqd; print(aqd.__version__)"

uv run python -c "import andalucia_quickdata as aqd; print(aqd.list_layers())"
```

### 4. Ciclo de desarrollo diario

```
Editas src/andalucia_quickdata/geo.py  (o stats.py, viz.py…)
        ↓  los cambios se reflejan al instante (modo editable)
uv run pytest          ← verificas que no rompiste nada
        ↓
Shift+Enter en el notebook ← ves el resultado visual inmediato
        ↓
git commit + push
```

### Comandos de referencia

| Tarea | Comando |
|-------|---------|
| Instalar (primera vez) | `uv pip install -e ".[dev]"` |
| Activar entorno | `.venv\Scripts\Activate.ps1` |
| Ejecutar tests | `uv run pytest` |
| Cobertura de tests | `uv run pytest --cov=andalucia_quickdata` |
| Ver versión | `uv run python -c "import andalucia_quickdata as aqd; print(aqd.__version__)"` |

---

## 📤 Publicar en PyPI (cuando el proyecto esté listo)

```powershell
# 1. Construir la distribución
python -m build

# 2. Verificar el paquete
twine check dist/*

# 3. Subir a Test PyPI (prueba previa)
twine upload --repository testpypi dist/*

# 4. Subir a PyPI oficial
twine upload dist/*

# 5. ¡Instalable por cualquiera!
pip install andalucia-quickdata
```

### Checklist antes de publicar

| | Tarea |
|-|-------|
| ✅ | Versión actualizada en `pyproject.toml` |
| ✅ | Todos los tests en verde (`uv run pytest`) |
| ✅ | `twine check dist/*` sin advertencias |
| ✅ | Tag de git: `git tag v0.1.0 && git push --tags` |

---

## 🤝 Contribuir

1. Haz un **fork** del repositorio.
2. Crea una rama: `git checkout -b feature/nueva-capa`.
3. Añade tu capa en `constants.py` (sigue el patrón existente).
4. Escribe un test en `tests/`.
5. Abre un **Pull Request**.

---

## 📄 Licencia

[MIT](LICENSE)

---

## 🙏 Fuentes de datos

| Fuente | Descripción |
|--------|-------------|
| [DERA — Junta de Andalucía](https://www.juntadeandalucia.es/institutodeestadisticaycartografia/DERA/) | Capas vectoriales WFS |
| [SIMA — IECA](https://www.juntadeandalucia.es/institutodeestadisticaycartografia/sima/) | Fichas estadísticas municipales |
| [Portal de Datos Abiertos de Andalucía](https://www.juntadeandalucia.es/datosabiertos/) | Open Data de la Junta |
| [INE — Instituto Nacional de Estadística](https://www.ine.es/) | Códigos INE municipales |
