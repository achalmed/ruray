/* ============================================================================================================
   estudio-anfitrion.js — el cromo del estudio con el TEMA DE QUIEN LO MUESTRA (2026-10-27).

   Edison pidió que Prensa se vea como una pantalla más de Qillqa: «esos módulos tienen sus propios colores… hay que
   migrarlos a Qillqa». Y fijó que los editores sigan OSCUROS en los dos modos («editores siempre oscuros»): se pintan
   con la paleta oscura del anfitrión, su tinta como acento y su letra, no con el grafito y el vino de antes.

   Cómo: el anfitrión de Tiqsi publica `window.tiqsiTema` (modo, paleta, paletaOscura, fuente, avisoBreve) al
   activarse. Este guion, cargado SIN defer en la cabecera de cada editor (después de estudio-tema.css), lo busca en
   el marco de arriba (o en el de más arriba: miniPaint va dentro de foto.html) y reescribe las variables --est-*
   sobre <html>. Marca <html data-anfitrion>: la cabecera deja su título (lo dice la franja del anfitrión).
   Los avisos del editor (`toast`) pasan al aviso breve del anfitrión, si lo tiene.

   Sin anfitrión (la página abierta suelta, o un marco de otro origen) no hace nada: queda el tema de estudio-tema.css.
   Solo el CROMO: el lienzo y lo que se exporta (plantillas, revelado, marcos) siguen con los tokens de la marca.
   ============================================================================================================ */
(function () {
  var tema = null;
  try {
    for (var w = window; w.parent && w.parent !== w; ) {
      w = w.parent;
      if (w.tiqsiTema) { tema = w.tiqsiTema; break; }
    }
  } catch (e) { /* un marco de otro origen: queda el tema propio */ }
  if (!tema || !tema.paletaOscura) return;

  var P = tema.paletaOscura;
  var raiz = document.documentElement;
  function poner(nombre, valor) { if (valor) raiz.style.setProperty("--est-" + nombre, valor); }
  // Las mezclas salen como colores concretos, no como color-mix(): foto.html lee algunos tokens para pintar sobre un
  // lienzo (histograma, curvas) y el lienzo no entiende cualquier sintaxis de CSS.
  function rgb(c) {
    var m = /^#([0-9a-f]{6})$/i.exec(String(c).trim());
    if (m) return [parseInt(m[1].slice(0, 2), 16), parseInt(m[1].slice(2, 4), 16), parseInt(m[1].slice(4, 6), 16), 1];
    m = /^rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)\s*(?:,\s*([\d.]+)\s*)?\)$/i.exec(String(c).trim());
    return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null;
  }
  function mezcla(a, b, pct) {
    var x = rgb(a), y = b === "transparent" ? (x && [x[0], x[1], x[2], 0]) : rgb(b);
    if (!x || !y) return "color-mix(in srgb, " + a + ", " + b + " " + pct + "%)";
    var t = pct / 100, c = [0, 1, 2, 3].map(function (i) { return x[i] + (y[i] - x[i]) * t; });
    return "rgba(" + Math.round(c[0]) + ", " + Math.round(c[1]) + ", " + Math.round(c[2]) + ", " + Math.round(c[3] * 1000) / 1000 + ")";
  }
  var primario = P.guinda || P.texto;

  // superficies: el pozo del lienzo es el oscuro de los visores; la aplicación, el fondo; paneles y controles suben
  poner("sup-0", P.oscuroVisor);
  poner("sup-1", P.fondo);
  poner("sup-2", P.superficieTenue || P.fondo);
  poner("sup-3", P.superficie);
  poner("sup-4", P.superficieMedia);
  poner("sup-hover", mezcla(P.superficieMedia, P.texto, 8));
  poner("sup-activo", mezcla(P.superficieMedia, P.texto, 14));
  // bordes
  poner("borde", P.borde);
  poner("borde-control", P.bordeFuerte || P.borde);
  poner("borde-fuerte", P.apagado || P.bordeFuerte);
  // texto
  poner("texto", P.texto);
  poner("texto-2", P.textoSecundario);
  poner("texto-3", P.textoTenue);
  poner("texto-off", P.apagado || P.textoTenue);
  poner("texto-sobre-acento", P.sobrePrimario);
  // acento: la tinta del anfitrión (en oscuro, casi blanca: el relleno va claro y su texto oscuro)
  poner("acento", primario);
  poner("acento-hover", mezcla(primario, P.fondo, 16));
  poner("acento-linea", primario);
  poner("acento-suave", mezcla(primario, "transparent", 86));
  poner("acento-texto", primario);
  // el foco, en el azul del sistema (como los campos del anfitrión)
  poner("foco", "0 0 0 2px " + (P.acento || primario));
  // estados
  poner("aviso", P.aviso);
  poner("aviso-suave", P.avisoFondo);
  poner("peligro", P.error);
  poner("peligro-relleno", mezcla(P.error, P.oscuroVisor, 45));
  poner("exito", P.exito);
  poner("exito-suave", P.exitoFondo);
  // forma: la del anfitrión (redondeos y sombras suaves)
  poner("radio-sm", "6px");
  poner("radio", "8px");
  if (P.sombraFlotante || P.sombra) {
    poner("sombra-menu", P.sombraFlotante || P.sombra);
    poner("sombra-modal", P.sombraFlotante || P.sombra);
  }
  // letra
  poner("fuente", tema.fuente);
  // lienzo: el damero, apenas marcado
  poner("damero-a", P.fondo);
  poner("damero-b", P.oscuroVisor);
  raiz.setAttribute("data-anfitrion", "");

  // Los avisos del editor, como los del anfitrión: `toast(texto)` de cada página se cambia por el aviso breve.
  if (typeof tema.avisoBreve === "function") {
    document.addEventListener("DOMContentLoaded", function () {
      if (typeof window.toast === "function") window.toast = function (texto) { tema.avisoBreve(String(texto)); };
    });
  }
})();
