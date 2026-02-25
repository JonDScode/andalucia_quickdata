"""
viz.py
======
Módulo de Visualización Rápida — Genera mapas interactivos y estáticos
con una sola llamada usando Folium y Plotly como motores.

Uso básico
----------
>>> import andalucia_quickdata as aqd
>>> mapa = aqd.get_map('municipios', provincia='Malaga')
>>> stats = aqd.get_stats('renta_media', provincia='Malaga')
>>> merged = aqd.merge_geo_stats(mapa, stats)
>>> aqd.plot_choropleth(merged, column='renta_media')
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Paletas de color disponibles (nombre Plotly o Branca/Colorbrewer)
DEFAULT_COLORMAP = "YlOrRd"

# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------

def _validate_column(gdf, column: str) -> None:
    """Valida que la columna pedida exista en el GeoDataFrame."""
    if column not in gdf.columns:
        raise ValueError(
            f"Columna '{column}' no encontrada.\n"
            f"Columnas disponibles: {list(gdf.columns)}"
        )


def _centroid_andalucia():
    """Devuelve el centroide geográfico aproximado de Andalucía."""
    return [37.5, -4.5]


def _auto_zoom(gdf) -> int:
    """Calcula un nivel de zoom inicial razonable según el área del GDF."""
    try:
        bounds = gdf.total_bounds  # [minx, miny, maxx, maxy]
        span = max(bounds[2] - bounds[0], bounds[3] - bounds[1])
        if span < 1:
            return 11
        elif span < 3:
            return 9
        elif span < 6:
            return 8
        return 7
    except Exception:
        return 8


# ---------------------------------------------------------------------------
# Folium — mapas interactivos (Jupyter + HTML)
# ---------------------------------------------------------------------------

def plot_choropleth(
    gdf,
    column: str,
    title: str = "",
    colormap: str = DEFAULT_COLORMAP,
    tooltip_cols: Optional[list[str]] = None,
    save_html: Optional[str] = None,
    tiles: str = "CartoDB positron",
) -> "folium.Map":
    """
    Genera un mapa coroplético interactivo usando Folium.

    Parámetros
    ----------
    gdf : GeoDataFrame
        Datos geoespaciales con la columna de valor a visualizar.
        Normalmente el resultado de ``merge_geo_stats()``.
    column : str
        Nombre de la columna numérica que colorea el mapa.
    title : str, opcional
        Título que aparece en la leyenda del mapa.
    colormap : str, opcional
        Paleta de color (Branca/ColorBrewer). Por defecto ``'YlOrRd'``.
    tooltip_cols : list[str], opcional
        Columnas que se muestran al pasar el ratón. Por defecto muestra
        el nombre del municipio y el valor de ``column``.
    save_html : str, opcional
        Ruta donde guardar el mapa como fichero HTML. Si es None no guarda.
    tiles : str, opcional
        Proveedor de tiles base. Por defecto ``'CartoDB positron'``.

    Devuelve
    --------
    folium.Map con el mapa listo para mostrar en Jupyter.

    Ejemplos
    --------
    >>> m = aqd.plot_choropleth(merged, column='renta_media',
    ...                         title='Renta media por municipio (Málaga)')
    >>> m  # Muestra el mapa en Jupyter
    """
    try:
        import folium
        import branca.colormap as cm
    except ImportError as exc:
        raise ImportError(
            "Instala 'folium' y 'branca' para usar plot_choropleth: "
            "pip install folium branca"
        ) from exc

    _validate_column(gdf, column)

    # Reproyectar a WGS84 si hace falta
    if gdf.crs and str(gdf.crs) != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")

    # Calcular centroide y zoom automático
    centroid = _centroid_andalucia()
    try:
        centroid = [gdf.geometry.centroid.y.mean(), gdf.geometry.centroid.x.mean()]
    except Exception:
        pass

    zoom = _auto_zoom(gdf)
    fmap = folium.Map(location=centroid, zoom_start=zoom, tiles=tiles)

    # Escala de color
    col_clean = gdf[column].dropna()
    if col_clean.empty:
        logger.warning("La columna '%s' no tiene valores numéricos válidos.", column)
        return fmap

    vmin, vmax = float(col_clean.min()), float(col_clean.max())

    colormap_obj = cm.linear.__getattribute__(colormap.replace("-", "_")).scale(vmin, vmax)
    colormap_obj.caption = title or column.replace("_", " ").title()

    # Tooltip
    if tooltip_cols is None:
        name_candidates = [c for c in gdf.columns if any(k in c.lower() for k in ("nombre", "munic", "name", "nom"))]
        tooltip_cols = (name_candidates[:1] if name_candidates else []) + [column]

    tooltip = folium.GeoJsonTooltip(
        fields=[c for c in tooltip_cols if c in gdf.columns],
        aliases=[c.replace("_", " ").title() for c in tooltip_cols if c in gdf.columns],
        localize=True,
    )

    folium.GeoJson(
        gdf.__geo_interface__,
        name=title or column,
        style_function=lambda feat: {
            "fillColor": colormap_obj(feat["properties"].get(column) or vmin),
            "color":     "white",
            "weight":    0.5,
            "fillOpacity": 0.75,
        },
        tooltip=tooltip,
    ).add_to(fmap)

    colormap_obj.add_to(fmap)
    folium.LayerControl().add_to(fmap)

    if save_html:
        out_path = Path(save_html)
        fmap.save(str(out_path))
        logger.info("Mapa guardado en: %s", out_path.resolve())

    return fmap


def plot_points(
    gdf,
    popup_col: Optional[str] = None,
    color: str = "#e74c3c",
    radius: int = 6,
    title: str = "",
    save_html: Optional[str] = None,
    tiles: str = "CartoDB positron",
) -> "folium.Map":
    """
    Visualiza una capa de puntos (hospitales, colegios, etc.) sobre un mapa.

    Parámetros
    ----------
    gdf : GeoDataFrame
        Capa de puntos (hospitales, colegios, farmacias…).
    popup_col : str, opcional
        Columna cuyo valor aparece al hacer clic en el punto.
    color : str, opcional
        Color hexadecimal de los marcadores. Por defecto rojo.
    radius : int, opcional
        Radio del círculo (en píxeles).
    title : str, opcional
        Título para el panel del mapa.
    save_html : str, opcional
        Ruta donde guardar el mapa como HTML.
    tiles : str, opcional
        Proveedor de tiles base.

    Devuelve
    --------
    folium.Map

    Ejemplos
    --------
    >>> hospitales = aqd.get_map('hospitales', provincia='Granada')
    >>> aqd.plot_points(hospitales, popup_col='nombre')
    """
    try:
        import folium
    except ImportError as exc:
        raise ImportError(
            "Instala 'folium' para usar plot_points: pip install folium"
        ) from exc

    if gdf.crs and str(gdf.crs) != "EPSG:4326":
        gdf = gdf.to_crs("EPSG:4326")

    centroid = _centroid_andalucia()
    try:
        centroid = [gdf.geometry.centroid.y.mean(), gdf.geometry.centroid.x.mean()]
    except Exception:
        pass

    zoom = _auto_zoom(gdf)
    fmap = folium.Map(location=centroid, zoom_start=zoom, tiles=tiles)

    for _, row in gdf.iterrows():
        try:
            geom = row.geometry
            if geom is None or geom.is_empty:
                continue
            lat = geom.centroid.y if geom.geom_type != "Point" else geom.y
            lon = geom.centroid.x if geom.geom_type != "Point" else geom.x
            popup_text = str(row[popup_col]) if popup_col and popup_col in row else ""
            folium.CircleMarker(
                location=[lat, lon],
                radius=radius,
                color=color,
                fill=True,
                fill_color=color,
                fill_opacity=0.7,
                popup=folium.Popup(popup_text, max_width=250) if popup_text else None,
            ).add_to(fmap)
        except Exception as exc:
            logger.debug("Fila ignorada al plotear puntos: %s", exc)

    if save_html:
        out_path = Path(save_html)
        fmap.save(str(out_path))
        logger.info("Mapa guardado en: %s", out_path.resolve())

    return fmap


def plot_bar(
    df: "pd.DataFrame",
    x: str,
    y: str,
    title: str = "",
    top_n: int = 20,
    color_col: Optional[str] = None,
    horizontal: bool = True,
) -> "plotly.graph_objects.Figure":
    """
    Genera un gráfico de barras interactivo con Plotly.

    Parámetros
    ----------
    df : DataFrame
        Datos tabulares (resultado de ``get_stats()``).
    x : str
        Columna para el eje X (o eje Y si ``horizontal=True``).
    y : str
        Columna de valores numéricos.
    title : str, opcional
        Título del gráfico.
    top_n : int, opcional
        Muestra solo los ``top_n`` registros con mayor valor.
    color_col : str, opcional
        Columna para colorear las barras.
    horizontal : bool, opcional
        Si True (por defecto), las barras son horizontales.

    Devuelve
    --------
    plotly.graph_objects.Figure

    Ejemplos
    --------
    >>> df = aqd.get_stats('tasa_paro', provincia='Sevilla')
    >>> aqd.plot_bar(df, x='nombre', y='tasa_paro',
    ...              title='Tasa de paro en Sevilla (Top 20)')
    """
    try:
        import plotly.express as px
    except ImportError as exc:
        raise ImportError(
            "Instala 'plotly' para usar plot_bar: pip install plotly"
        ) from exc

    df_plot = df.copy()
    df_plot[y] = df_plot[y].pipe(lambda s: s)  # asegurar numérico
    df_plot = (
        df_plot.sort_values(y, ascending=False)
        .head(top_n)
        .reset_index(drop=True)
    )

    kwargs = dict(
        data_frame=df_plot,
        x=y if horizontal else x,
        y=x if horizontal else y,
        title=title or f"{y.replace('_', ' ').title()} por {x.replace('_', ' ')}",
        text_auto=".2f",
        orientation="h" if horizontal else "v",
        color=color_col,
        color_continuous_scale=DEFAULT_COLORMAP,
        template="plotly_white",
    )
    fig = px.bar(**kwargs)
    fig.update_layout(
        yaxis={"categoryorder": "total ascending"} if horizontal else {},
        font=dict(family="Arial", size=13),
        margin=dict(l=20, r=20, t=50, b=20),
    )
    return fig


def plot_scatter(
    df: "pd.DataFrame",
    x: str,
    y: str,
    label_col: Optional[str] = None,
    title: str = "",
    size_col: Optional[str] = None,
) -> "plotly.graph_objects.Figure":
    """
    Diagrama de dispersión interactivo entre dos indicadores.

    Ideal para correlacionar, por ejemplo, renta media vs. tasa de paro
    en todos los municipios de Andalucía.

    Parámetros
    ----------
    df : DataFrame
        DataFrame con al menos las columnas ``x`` e ``y``.
    x : str
        Columna del eje X.
    y : str
        Columna del eje Y.
    label_col : str, opcional
        Columna de etiquetas para cada punto (nombre del municipio).
    title : str, opcional
        Título del gráfico.
    size_col : str, opcional
        Columna para escalar el tamaño del punto (p.ej. población).

    Devuelve
    --------
    plotly.graph_objects.Figure

    Ejemplos
    --------
    >>> renta = aqd.get_stats('renta_media')
    >>> paro  = aqd.get_stats('tasa_paro')
    >>> df = renta.merge(paro, on='codigo_ine')
    >>> aqd.plot_scatter(df, x='renta_media', y='tasa_paro',
    ...                  label_col='nombre', title='Renta vs Paro')
    """
    try:
        import plotly.express as px
    except ImportError as exc:
        raise ImportError(
            "Instala 'plotly' para usar plot_scatter: pip install plotly"
        ) from exc

    fig = px.scatter(
        df,
        x=x,
        y=y,
        text=label_col,
        size=size_col,
        title=title or f"{x.replace('_', ' ').title()} vs {y.replace('_', ' ').title()}",
        template="plotly_white",
        trendline="ols",
        hover_name=label_col,
    )
    fig.update_traces(textposition="top center", marker=dict(opacity=0.7))
    fig.update_layout(font=dict(family="Arial", size=13))
    return fig
