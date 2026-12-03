#!/usr/bin/env python3
"""Virado cálido de FUERO: le da a todas las fotos de portada la misma temperatura.

Lee la foto original de img-original/<id>.jpg y escribe la versión virada en
img/<id>.jpg, que es la que publica el sitio. Las originales no se tocan, así que
el virado se puede ajustar y volver a correr las veces que haga falta.

El tratamiento tiene dos partes:
1. Un mapa de degradé que lleva las sombras a un marrón tinta, los medios a
   terracota y las luces a crema. Se mezcla con la foto en una proporción
   moderada, así que la imagen sigue siendo una foto y no un afiche.
2. Un balance cálido suave sobre la foto original antes de mezclar (más rojo,
   menos azul), para que los cielos grises no queden lavados.

Uso:
  python3 scripts/virar.py            vira las que falten
  python3 scripts/virar.py --todas    vuelve a virar todas desde la original
  python3 scripts/virar.py <id> ...   solo esas
"""
import os
import sys

import numpy as np
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ORIG = os.path.join(RAIZ, "img-original")
DEST = os.path.join(RAIZ, "img")

# paradas del degradé: luminancia (0 a 1) -> color
PARADAS = [
    (0.00, (34, 20, 14)),     # tinta cálida
    (0.42, (150, 74, 48)),    # terracota
    (0.72, (214, 150, 98)),   # arena
    (1.00, (252, 240, 222)),  # crema
]
MEZCLA = 0.42      # cuánto del degradé entra en la foto
BALANCE = (1.05, 1.00, 0.88)  # ganancia por canal antes de mezclar
CONTRASTE = 1.06


def mapa(lum):
    xs = np.array([p[0] for p in PARADAS])
    salida = np.empty(lum.shape + (3,), dtype=np.float32)
    for c in range(3):
        salida[..., c] = np.interp(lum, xs, [p[1][c] for p in PARADAS])
    return salida


def virar(origen, destino):
    im = Image.open(origen).convert("RGB")
    a = np.asarray(im, dtype=np.float32)
    lum = (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]) / 255.0
    calida = np.clip(a * np.array(BALANCE, dtype=np.float32), 0, 255)
    mezcla = calida * (1 - MEZCLA) + mapa(lum) * MEZCLA
    mezcla = np.clip((mezcla - 128) * CONTRASTE + 128, 0, 255).astype(np.uint8)
    Image.fromarray(mezcla).save(destino, "JPEG", quality=80, optimize=True, progressive=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    todas = "--todas" in sys.argv
    os.makedirs(DEST, exist_ok=True)
    ids = args or sorted(f[:-4] for f in os.listdir(ORIG) if f.endswith(".jpg"))
    hechas = 0
    for ident in ids:
        origen = os.path.join(ORIG, ident + ".jpg")
        destino = os.path.join(DEST, ident + ".jpg")
        if not os.path.exists(origen):
            print("FALTA original", ident, file=sys.stderr)
            continue
        if not (todas or args) and os.path.exists(destino) and \
                os.path.getmtime(destino) >= os.path.getmtime(origen):
            continue
        virar(origen, destino)
        hechas += 1
    print(f"{hechas} fotos viradas")


if __name__ == "__main__":
    main()
