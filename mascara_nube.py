"""Qué píxel es nube y cuál no tiene dato. Única dueña de esa decisión.

Las nubes de hielo salen celestes en la composición térmica, no blancas, así que
buscar blanco deja pasar la mayoría. La fuente buena es la clasificación de escena
(SCL) que trae cada producto L2A de Sentinel-2. Medido el 2026-12-25 sobre 70
escenas leídas a ojo: SCL reconoce 38 de 40 nubladas; la regla de blanco, 3.
"""
import os

import numpy as np
from PIL import Image

# SCL: 0 sin dato, 8 nube probable, 9 nube segura. El cirro (10) queda fuera:
# en Antillanca del 2026-12-15 marcaba 79 % de una escena despejada.
SCL_NUBE = (8, 9)
SCL_SIN_DATO = 0
BRILLO_SIN_DATO = 5


# Códigos de <fecha>_NUBE.png, que publica Landsat-v1 desde QA_PIXEL. El cirro
# (2) queda fuera, igual que en Sentinel-2.
LANDSAT_NUBE = 1
LANDSAT_SIN_DATO = 255


def _leer_clases(carpeta, archivo, shape):
    ruta = os.path.join(carpeta, archivo)
    if not os.path.exists(ruta):
        return None
    with Image.open(ruta) as img:
        return np.array(img.resize((shape[1], shape[0]), Image.NEAREST))


def leer_scl(carpeta, fecha, shape):
    """Lee <fecha>_SCL.png al tamaño de la imagen. None si no está."""
    return _leer_clases(carpeta, f"{fecha}_SCL.png", shape)


def leer_nube_landsat(carpeta, fecha, shape):
    """Lee <fecha>_NUBE.png al tamaño de la imagen. None si no está."""
    return _leer_clases(carpeta, f"{fecha}_NUBE.png", shape)


def _nube_por_color(termica, rgb):
    """Respaldo sin SCL: brillante en SWIR y en visible, y sin tono rojo."""
    t = termica.astype(int)
    return ((t[..., 0] > 70) & (t[..., 1] > 70) & (t[..., 2] >= t[..., 1] - 15)
            & (rgb.astype(int).mean(axis=2) > 150))


def _nube_por_blanco(termica):
    """Último recurso: blanco casi puro. Deja pasar la mayoría de las nubes."""
    t = termica.astype(int)
    return (t.mean(axis=2) > 220) & (t.max(axis=2) - t.min(axis=2) < 15)


def mascara_s2(termica, rgb, scl):
    """Retorna (nube, sin_dato, fuente); fuente es 'SCL', 'color' o 'blanco'."""
    sin_dato = termica.astype(int).mean(axis=2) < BRILLO_SIN_DATO
    if scl is not None:
        nube, fuente = np.isin(scl, SCL_NUBE), "SCL"
        sin_dato = sin_dato | (scl == SCL_SIN_DATO)
    elif rgb is not None and rgb.shape == termica.shape:
        nube, fuente = _nube_por_color(termica, rgb), "color"
    else:
        nube, fuente = _nube_por_blanco(termica), "blanco"
    return nube & ~sin_dato, sin_dato, fuente


def mascara_landsat(clases, shape):
    """Retorna (nube, sin_dato, fuente); fuente es 'QA' o 'ninguna'.

    Sin máscara oficial no se adivina: la paleta térmica no tiene blanco.
    """
    if clases is None:
        nada = np.zeros(shape, bool)
        return nada, nada.copy(), "ninguna"
    return clases == LANDSAT_NUBE, clases == LANDSAT_SIN_DATO, "QA"
