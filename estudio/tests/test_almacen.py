"""estudio/tests/test_almacen.py — el almacén del estudio fusiona las listas por id (2026-11-21).

El 2026-11-21 a las 09:36 una pestaña del editor de piezas abierta desde antes guardó «Mis ediciones» con su copia de
la lista y borró diez ediciones que otra persona había agregado mientras tanto. Desde entonces el editor manda esa lista
con `fusion`: el servidor la une con lo que ya está en disco y recuerda lo borrado como lápida. Estas pruebas imitan dos
pestañas sobre el mismo almacén.
"""
import importlib.util
import json
import time

import pytest

from conftest import RAIZ

SRV = RAIZ / "editor" / "servidor" / "servidor.py"
CLAVE = "identidad_editor_ediciones_v1"
REGLA = {"por": "id"}


@pytest.fixture
def srv(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("servidor_editor_almacen", SRV)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "DIR_ALMACEN", str(tmp_path / "almacen"))
    return mod


def _ed(i, fecha, **resto):
    return {"id": "e%d" % i, "nombre": "Edición %d" % i, "fecha": fecha, **resto}


def _guardar(srv, lista, borradas=None):
    regla = dict(REGLA, borradas=borradas) if borradas else REGLA
    respuesta, codigo = srv.almacen_post({"claves": {CLAVE: lista}, "fusion": {CLAVE: regla}})
    assert codigo == 200, respuesta
    return respuesta["fusionadas"][CLAVE]


def _en_disco(srv):
    return srv.almacen_leer_todo()[CLAVE]


def _lapidas(srv):
    with open(srv._almacen_path(CLAVE), encoding="utf-8") as f:
        return json.load(f).get("lapidas", {})


def test_la_pestana_vieja_no_borra_lo_que_no_conocia(srv):
    """Pestaña A abre con e1; pestaña B agrega e2 y e3; A guarda su e1 editada: e2 y e3 siguen ahí."""
    _guardar(srv, [_ed(1, 100)])
    vieja = json.loads(json.dumps(_en_disco(srv)))                         # lo que A leyó al abrir
    _guardar(srv, [_ed(3, 300), _ed(2, 200), _ed(1, 100)])                 # B agrega dos
    vieja[0]["fecha"] = 400                                                # A sigue editando e1
    fusion = _guardar(srv, vieja)
    assert [e["id"] for e in fusion] == ["e3", "e2", "e1"]
    assert _en_disco(srv) == fusion and fusion[2]["fecha"] == 400


def test_la_pestana_vieja_no_pisa_una_edicion_mas_nueva(srv):
    """B cambió e1 después de que A la leyera; A guarda otra cosa con su e1 vieja: queda la de B."""
    _guardar(srv, [_ed(1, 100), _ed(2, 100)])
    vieja = _en_disco(srv)
    _guardar(srv, [_ed(1, 500, nombre="de B"), _ed(2, 100)])
    vieja[1] = _ed(2, 600, nombre="de A")
    fusion = {e["id"]: e for e in _guardar(srv, vieja)}
    assert fusion["e1"]["nombre"] == "de B" and fusion["e2"]["nombre"] == "de A"


def test_borrar_sigue_funcionando_y_la_pestana_vieja_no_lo_resucita(srv):
    """A borra e2 (lápida); B, que aún tenía e2 sin tocar, guarda: e2 no vuelve."""
    _guardar(srv, [_ed(1, 100), _ed(2, 100)])
    vieja_b = _en_disco(srv)
    ahora = time.time() * 1000
    assert [e["id"] for e in _guardar(srv, [_ed(1, 100)], borradas={"e2": ahora})] == ["e1"]
    vieja_b[0]["fecha"] = ahora + 10
    assert [e["id"] for e in _guardar(srv, vieja_b)] == ["e1"]
    assert "e2" in _lapidas(srv)


def test_lo_cambiado_despues_del_borrado_sobrevive(srv):
    """Si alguien siguió editando e2 después de que otro la borrara, su trabajo no se pierde."""
    t = time.time() * 1000
    _guardar(srv, [_ed(1, t), _ed(2, t)])
    _guardar(srv, [_ed(1, t)], borradas={"e2": t + 100})
    assert [e["id"] for e in _guardar(srv, [_ed(1, t), _ed(2, t + 50)])] == ["e1"]       # antes del borrado: no vuelve
    assert [e["id"] for e in _guardar(srv, [_ed(1, t), _ed(2, t + 200)])] == ["e1", "e2"]  # después: se conserva


def test_borradas_como_lista_y_lapidas_vencidas(srv):
    _guardar(srv, [_ed(1, 100), _ed(2, 100)])
    assert [e["id"] for e in _guardar(srv, [_ed(1, 100)], borradas=["e2"])] == ["e1"]
    viejo = (time.time() - (srv.LAPIDAS_DIAS + 1) * 86400) * 1000
    assert srv._lapidas_validas({"e9": viejo, "e8": "x", "e7": time.time() * 1000}, time.time() * 1000).keys() == {"e7"}


def test_sin_fusion_se_reemplaza_como_siempre_y_conserva_las_lapidas(srv):
    """Un editor sin `fusion` (otra clave, o una pestaña de antes del arreglo) reemplaza; las lápidas no se pierden."""
    _guardar(srv, [_ed(1, 100), _ed(2, 100)], borradas={"e3": time.time() * 1000})
    respuesta, codigo = srv.almacen_post({"clave": CLAVE, "datos": [_ed(1, 100)]})
    assert codigo == 200 and "fusionadas" not in respuesta and _en_disco(srv) == [_ed(1, 100)]
    assert "e3" in _lapidas(srv)
    # La forma de una sola clave también admite fusion ({por, borradas} directo).
    respuesta, _ = srv.almacen_post({"clave": CLAVE, "datos": [_ed(4, 100)], "fusion": REGLA})
    assert [e["id"] for e in respuesta["fusionadas"][CLAVE]] == ["e1", "e4"]


def test_lo_que_no_es_lista_o_no_tiene_id(srv):
    """Un valor que no es lista se guarda tal cual; los elementos sin id quedan como los manda la pestaña."""
    respuesta, codigo = srv.almacen_post({"claves": {CLAVE: None}, "fusion": {CLAVE: REGLA}})
    assert codigo == 200 and _en_disco(srv) is None
    _guardar(srv, ["suelto", _ed(1, 100)])
    assert _guardar(srv, [{"sin": "id"}, _ed(2, 100)]) == [_ed(1, 100), {"sin": "id"}, _ed(2, 100)]
    # `almacen_fusionar` devuelve (lista unida, resumen) desde el 2026-11-29: ni un `por` que no es un campo
    # ni una clave que se sale del almacén dan lista NI resumen.
    assert srv.almacen_fusionar(CLAVE, [], por="no vale!") == (None, None)
    assert srv.almacen_fusionar("../fuera", []) == (None, None)


def test_el_orden_de_lo_que_no_conocia_se_respeta(srv):
    """Lo que la pestaña no conocía vuelve en su lugar relativo, no al final."""
    _guardar(srv, [_ed(1, 1), _ed(2, 1), _ed(3, 1), _ed(4, 1)])
    assert [e["id"] for e in _guardar(srv, [_ed(9, 1), _ed(1, 1), _ed(3, 1)])] == ["e9", "e1", "e2", "e3", "e4"]
