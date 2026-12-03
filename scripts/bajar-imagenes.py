#!/usr/bin/env python3
"""Lee noticias.json, baja cada `imagen_origen` a img-original/<id>.jpg y deja
`imagen` apuntando a /img/<id>.jpg, que es la versión con el virado cálido que arma
scripts/virar.py (este script lo llama al final). Se puede correr las veces que
haga falta: salta las que ya están bajadas.

Las fotos quedan en JPEG progresivo de hasta 1400 px de ancho (no se agrandan las
más chicas), y las que son más altas que 4:3 se recortan a 3:2. Entre descarga y descarga espera un poco, porque Wikimedia corta con
429 si se le piden muchas seguidas, y ante un 429 reintenta con espera creciente.
"""
import io
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import virar  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JSON = os.path.join(RAIZ, "noticias.json")
IMG = os.path.join(RAIZ, "img-original")
ANCHO = 1400
PAUSA = 2.0
UA = "FUERO-site-builder/1.0 (https://fuero.com.ar)"
os.makedirs(IMG, exist_ok=True)


def slug(txt):
    txt = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", txt.lower()).strip("-")[:60]


def bajar(url):
    for intento in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            return urllib.request.urlopen(req, timeout=30).read()
        except urllib.error.HTTPError as ex:
            if ex.code != 429 or intento == 4:
                raise
            espera = 10 * (intento + 1)
            print(f"     429, espero {espera} s", file=sys.stderr)
            time.sleep(espera)


data = json.load(open(JSON, encoding="utf-8"))
primera = True
for n in data["notas"]:
    n.setdefault("id", slug(n["titulo"]))
    origen = n.get("imagen_origen")
    destino = os.path.join(IMG, n["id"] + ".jpg")
    if not origen:
        continue
    if os.path.exists(destino):
        n["imagen"] = "/img/" + n["id"] + ".jpg"
        continue
    if not primera:
        time.sleep(PAUSA)
    primera = False
    try:
        raw = bajar(origen)
        foto = Image.open(io.BytesIO(raw)).convert("RGB")
        if foto.height > foto.width * 3 / 4:
            # vertical o casi cuadrada: se recorta a 3:2 para que la nota no abra con
            # una foto más alta que la pantalla. El corte se corre un poco hacia arriba,
            # donde suele estar el frente del edificio o la cara.
            alto = round(foto.width * 2 / 3)
            arriba = round((foto.height - alto) * 0.35)
            foto = foto.crop((0, arriba, foto.width, arriba + alto))
        if foto.width > ANCHO:
            foto = foto.resize((ANCHO, round(foto.height * ANCHO / foto.width)), Image.LANCZOS)
        foto.save(destino, "JPEG", quality=78, optimize=True, progressive=True)
        n["imagen"] = "/img/" + n["id"] + ".jpg"
        print("ok  ", n["id"], len(raw) // 1024, "KB ->", os.path.getsize(destino) // 1024,
              "KB", f"{foto.width}x{foto.height}")
    except Exception as ex:
        print("FALLO", n["id"], ex, file=sys.stderr)
        n.pop("imagen", None)

json.dump(data, open(JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
virar.main()
