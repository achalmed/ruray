"""estudio/tests/test_shorts_perfil.py — `imagen: perfil` en un lote de cortes toma el retrato del perfil de marca
(IDENTIDAD_PERFIL, `retratos/recorte-titular.png` a su lado) en vez de una ruta escrita a mano (P345, 2026-11-14)."""
import importlib.util
import json

import pytest

from conftest import RAIZ

RUTA = RAIZ / "video" / "shorts" / "shorts.py"


@pytest.fixture()
def shorts():
    spec = importlib.util.spec_from_file_location("shorts_perfil", RUTA)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _lote(tmp_path, **extra):
    lote = {"tipo": "lote_cortes", "episodio": "ep00", "audio": "directo.m4a",
            "cortes": [{"id": "E0-1", "entra": "0:01", "sale": "0:05", "formato": "audiograma"},
                       {"id": "E0-2", "entra": "0:06", "sale": "0:09", "imagen": "otra.png"}]}
    lote.update(extra)
    ruta = tmp_path / "lote.json"
    ruta.write_text(json.dumps(lote), encoding="utf-8")
    return str(ruta)


def test_imagen_perfil_sale_del_perfil_de_marca(shorts, tmp_path, monkeypatch):
    marca = tmp_path / "perfil" / "marca"
    monkeypatch.setenv("IDENTIDAD_PERFIL", str(marca / "perfil.json"))
    lote = shorts.leer_lote(_lote(tmp_path, imagen="perfil"))
    esperado = str(marca / "retratos" / "recorte-titular.png")
    assert lote["_imagen"] == esperado
    assert lote["cortes"][0]["_imagen"] == esperado                      # el corte hereda el del lote
    assert lote["cortes"][1]["_imagen"] == str(tmp_path / "otra.png")   # una ruta propia manda


def test_identidad_perfil_puede_ser_la_carpeta(shorts, tmp_path, monkeypatch):
    marca = tmp_path / "marca"
    marca.mkdir()
    monkeypatch.setenv("IDENTIDAD_PERFIL", str(marca))
    assert shorts.retrato_del_perfil() == str(marca / "retratos" / "recorte-titular.png")


def test_sin_identidad_perfil_se_detiene(shorts, tmp_path, monkeypatch):
    monkeypatch.delenv("IDENTIDAD_PERFIL", raising=False)
    with pytest.raises(SystemExit):
        shorts.leer_lote(_lote(tmp_path, imagen="perfil"))


def test_una_ruta_sigue_siendo_relativa_al_lote(shorts, tmp_path, monkeypatch):
    monkeypatch.delenv("IDENTIDAD_PERFIL", raising=False)
    lote = shorts.leer_lote(_lote(tmp_path, imagen="retrato.png"))
    assert lote["_imagen"] == str(tmp_path / "retrato.png")


def test_las_rutas_del_lote_expanden_el_entorno(shorts, tmp_path, monkeypatch):
    """Los lotes citan el almacén de vídeo por variable ($VIDEOS_DIR/…); sin ella en el entorno, el lote no se lee."""
    monkeypatch.setenv("VIDEOS_DIR", str(tmp_path / "videos"))
    lote = shorts.leer_lote(_lote(tmp_path, audio="$VIDEOS_DIR/radio/directo.m4a", salida="$VIDEOS_DIR/radio/cortes"))
    assert lote["_audio"] == str(tmp_path / "videos" / "radio" / "directo.m4a")
    assert lote["_salida"] == str(tmp_path / "videos" / "radio" / "cortes")
    monkeypatch.delenv("VIDEOS_DIR")
    with pytest.raises(SystemExit):
        shorts.leer_lote(_lote(tmp_path, audio="$VIDEOS_DIR/radio/directo.m4a"))


def test_preparar_render_da_nombres_y_orden_sin_escribir(shorts, tmp_path, kit):
    """`preparar_render` (lo que comparten `render` y los reels de Kuyuy): el nombre delata el borrador y la muestra."""
    (tmp_path / "directo.m4a").write_bytes(b"")
    (tmp_path / "otra.png").write_bytes(b"")
    lote = shorts.leer_lote(_lote(tmp_path, imagen="otra.png"))
    m, ajustes = shorts.Marca(), shorts._json(str(RUTA.parent / "redes.json"))
    p = shorts.preparar_render(m, lote, lote["cortes"][0], "reels", ajustes, muestra=2)
    assert p["salida"].endswith("ep00-e0-1-reels-muestra-por-verificar.mp4") and p["dur"] == 2
    assert p["ass"].endswith(".ass") and p["cmd"][0] == "ffmpeg" and p["palabras"] is None
    assert not (tmp_path / "cortes").exists()                            # no escribe nada
