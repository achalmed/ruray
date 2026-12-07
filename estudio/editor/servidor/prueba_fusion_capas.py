# -*- coding: utf-8 -*-
"""Reproduce el fallo que hacía desaparecer el trabajo y comprueba que ya no pasa.

Caso 1: alguien añade una capa por fuera y, después, una pestaña abierta antes guarda su copia vieja.
        Antes: la capa desaparecía. Ahora: tiene que sobrevivir.
Caso 2: una capa que el editor ya conocía y borró NO debe resucitar.
Caso 3: dos procesos escribiendo a la vez sobre la misma clave no se pisan.
"""
import importlib.util, json, os, sys, tempfile, time
from multiprocessing import Process

RUTA = os.path.expanduser("~/Documents/ruray/estudio/editor/servidor/servidor.py")
os.environ.setdefault("IDENTIDAD_PERFIL", "")
spec = importlib.util.spec_from_file_location("srv", RUTA)
srv = importlib.util.module_from_spec(spec)
sys.modules["srv"] = srv
spec.loader.exec_module(srv)

tmp = tempfile.mkdtemp()
srv.DIR_ALMACEN = tmp
CLAVE = "identidad_editor_ediciones_v1"

def edicion(mod, capas):
    return {"id": "e1", "nombre": "pieza", "fecha": 1, "mod": mod,
            "paginas": [{"objects": capas, "doc": {"w": 1080, "h": 1350}}]}

def capa(i, **extra):
    return dict({"type": "shape", "id": i}, **extra)

fallos = []

# ── Caso 1 ────────────────────────────────────────────────────────────────────
srv.almacen_guardar(CLAVE, [edicion(1000, [capa("a"), capa("b")])])
# Un guion añade una capa por fuera, EN SU SITIO. Ya no hace falta `ext`/`ext_antes`: la fusión
# empareja TODAS las capas por id y respeta el orden de la lista guardada, que es el orden de
# pintado. Quien escribe decide la posición poniendo la capa donde toca (lee la edición, la
# inserta y la manda), en vez de declarar detrás de qué capa iba.
srv.almacen_fusionar(CLAVE, [edicion(2000, [capa("a"), capa("fondo"), capa("b")])], por="id")
# la pestaña abierta antes guarda su copia, sin la capa nueva y con mod mayor (acaba de tocar algo)
srv.almacen_fusionar(CLAVE, [edicion(3000, [capa("a"), capa("b")])], por="id")
final = json.load(open(os.path.join(tmp, CLAVE + ".json")))["datos"][0]
ids = [o["id"] for o in final["paginas"][0]["objects"]]
if "fondo" not in ids:
    fallos.append(f"Caso 1: la capa añadida por fuera se perdió ({ids})")
elif ids.index("fondo") != ids.index("b") - 1:
    fallos.append(f"Caso 1: el fondo no quedó justo detrás de su texto ({ids})")

# ── Caso 2 ────────────────────────────────────────────────────────────────────
srv.almacen_guardar(CLAVE, [edicion(5000, [capa("a"), capa("vieja")])])
srv.almacen_fusionar(CLAVE, [edicion(6000, [capa("a")])], por="id",
                     capas_borradas=["vieja"])      # para borrarla, se dice cuál
final = json.load(open(os.path.join(tmp, CLAVE + ".json")))["datos"][0]
ids = [o["id"] for o in final["paginas"][0]["objects"]]
if "vieja" in ids:
    fallos.append(f"Caso 2: una capa borrada resucitó ({ids})")

# ── Caso 3: dos procesos a la vez ────────────────────────────────────────────
srv.almacen_guardar(CLAVE, [])
def escribir(desde, hasta):
    import importlib.util, sys
    s2 = importlib.util.module_from_spec(importlib.util.spec_from_file_location("srv2", RUTA))
    sys.modules["srv2"] = s2
    importlib.util.spec_from_file_location("srv2", RUTA).loader.exec_module(s2)
    s2.DIR_ALMACEN = tmp
    for i in range(desde, hasta):
        s2.almacen_fusionar(CLAVE, [{"id": f"x{i}", "mod": 1000 + i}], por="id")

ps = [Process(target=escribir, args=(0, 40)), Process(target=escribir, args=(40, 80))]
[p.start() for p in ps]; [p.join() for p in ps]
final = json.load(open(os.path.join(tmp, CLAVE + ".json")))["datos"]
if len(final) != 80:
    fallos.append(f"Caso 3: dos procesos se pisaron, quedaron {len(final)} de 80")

print("\n".join("FALLA · " + f for f in fallos) if fallos else
      "Los tres casos pasan: la capa externa sobrevive, la borrada no resucita y dos procesos no se pisan.")
sys.exit(1 if fallos else 0)
