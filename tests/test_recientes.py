"""tests/test_recientes.py — «Recientes» de Prensa (2026-11-21): lo último de los editores sin bajar el almacén, y la
miniatura de cada edición de piezas."""
import base64
import json
import os
import time

from ruray import comun
from ruray.pruebas import entorno  # noqa: F401 — fixture

CLAVE = comun.CLAVE_EDICIONES
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64


def _guardar_ediciones(lista):
    assert comun._guardar_almacen({"claves": {CLAVE: lista}})[1] == 200


def test_ediciones_por_fecha_sin_objetos_ni_archivadas(entorno):  # noqa: F811
    t = time.time() * 1000
    pagina = {"doc": {"w": 1080, "h": 1350}, "objects": [{"type": "text", "text": "pesado"}]}
    _guardar_ediciones([
        {"id": "e1", "nombre": "Vieja", "fecha": t - 5000, "paginas": [pagina]},
        {"id": "e2", "nombre": "Nueva", "fecha": t - 9000, "mod": t, "paginas": [pagina, pagina]},   # mod manda
        {"id": "e3", "nombre": "Archivada", "fecha": t + 1, "archivado": True, "paginas": [pagina]},
    ])
    r = comun._recientes()
    assert [e["id"] for e in r["ediciones"]] == ["e2", "e1"]
    e2 = r["ediciones"][0]
    assert e2["paginas"] == 2 and e2["w"] == 1080 and e2["h"] == 1350 and e2["mini"] == ""
    assert "objects" not in json.dumps(r)


def test_proyectos_de_fotos_medios_y_videos(entorno):  # noqa: F811
    _, srv = entorno
    for carpeta, nombre in ((srv.DIR_PROYECTOS_FOTO, "retrato"), (srv.DIR_PROYECTOS, "marco-plaza"),
                            (srv.DIR_PROYECTOS, "video-entrevista")):
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(carpeta, nombre + ".json"), "w") as f:
            f.write("{}")
    r = comun._recientes()
    assert [p["nombre"] for p in r["fotos"]] == ["retrato"]
    assert [p["nombre"] for p in r["medios"]] == ["marco-plaza"]
    assert [p["nombre"] for p in r["videos"]] == ["video-entrevista"]


def test_miniatura_de_una_edicion(entorno):  # noqa: F811
    _guardar_ediciones([{"id": "e9", "nombre": "Con miniatura", "fecha": time.time() * 1000, "paginas": []}])
    dato = "data:image/jpeg;base64," + base64.b64encode(JPEG).decode()
    respuesta, codigo = comun._guardar_miniatura({"id": "e9", "dataURL": dato})
    assert codigo == 200 and respuesta["mini"] == "edicion-mini/e9.jpg"
    assert comun._recientes()["ediciones"][0]["mini"].startswith("edicion-mini/e9.jpg?v=")


def test_miniatura_rechaza_lo_que_no_es_jpeg_o_un_id_raro(entorno):  # noqa: F811
    png = "data:image/png;base64," + base64.b64encode(b"\x89PNG....").decode()
    assert comun._guardar_miniatura({"id": "e1", "dataURL": png})[1] == 400
    falso = "data:image/jpeg;base64," + base64.b64encode(b"no soy jpeg").decode()
    assert comun._guardar_miniatura({"id": "e1", "dataURL": falso})[1] == 400
    bueno = "data:image/jpeg;base64," + base64.b64encode(JPEG).decode()
    assert comun._guardar_miniatura({"id": "../fuera", "dataURL": bueno})[1] == 400
    grande = "data:image/jpeg;base64," + base64.b64encode(JPEG + b"0" * comun.MAX_MINIATURA).decode()
    assert comun._guardar_miniatura({"id": "e1", "dataURL": grande})[1] == 400
