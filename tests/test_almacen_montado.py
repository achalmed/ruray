"""tests/test_almacen_montado.py — montado (Qillqa, Awana sola), el almacén fusiona las listas igual que el servidor
suelto: `_guardar_almacen` es `almacen_post` del estudio (2026-11-21, las diez ediciones que borró una pestaña vieja)."""
import time

from ruray import comun
from ruray.pruebas import entorno  # noqa: F401 — fixture

CLAVE = "identidad_editor_ediciones_v1"


def test_dos_pestanas_montadas_no_se_borran_lo_ajeno(entorno):  # noqa: F811
    _, srv = entorno
    t = time.time() * 1000
    regla = {CLAVE: {"por": "id"}}
    assert comun._guardar_almacen({"claves": {CLAVE: [{"id": "e1", "fecha": t}]}, "fusion": regla})[1] == 200
    vieja = srv.almacen_leer_todo()[CLAVE]                                       # la pestaña A abre
    nueva = [{"id": "e2", "fecha": t + 1}, {"id": "e1", "fecha": t}]
    assert comun._guardar_almacen({"claves": {CLAVE: nueva}, "fusion": regla})[1] == 200   # B agrega e2
    respuesta, codigo = comun._guardar_almacen({"claves": {CLAVE: vieja}, "fusion": regla})  # A autoguarda
    assert codigo == 200 and [e["id"] for e in respuesta["fusionadas"][CLAVE]] == ["e2", "e1"]
    # A borra e2 con lápida; B, que aún la tiene, guarda: no vuelve.
    borrado = {CLAVE: {"por": "id", "borradas": {"e2": t + 5}}}
    assert comun._guardar_almacen({"claves": {CLAVE: [{"id": "e1", "fecha": t}]}, "fusion": borrado})[1] == 200
    respuesta, _ = comun._guardar_almacen({"claves": {CLAVE: nueva}, "fusion": regla})
    assert [e["id"] for e in respuesta["fusionadas"][CLAVE]] == ["e1"]
