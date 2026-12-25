// Lamina molde del PPT: llena las marcas {{...}} y apunta los GIF a su imagen.
// Los mismos textos los escribe textos_lamina() en ppt_generator.py;
// tests/test_ppt_plantilla.py comprueba que los dos caminos digan lo mismo.
(function (raiz) {
  const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio',
                 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];

  const escaparXml = s => String(s)
    .replace(/&/g, '&amp;').replace(/</g, '&lt;')
    .replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&apos;');

  function textoPeriodo(desde, hasta) {
    const [y1, m1, d1] = desde.split('-').map(Number);
    const [y2, m2, d2] = hasta.split('-').map(Number);
    const fin = `${d2} de ${MESES[m2 - 1]} de ${y2}`;
    if (desde === hasta) return fin;
    if (y1 !== y2) return `${d1} de ${MESES[m1 - 1]} de ${y1} al ${fin}`;
    if (m1 !== m2) return `${d1} de ${MESES[m1 - 1]} al ${fin}`;
    return `${d1} al ${fin}`;
  }

  function textosLamina(volcan, desde, hasta) {
    const nombre = volcan.replace(/_/g, ' ');
    const [y, m] = hasta.split('-').map(Number);
    return {
      TITULO: `${nombre}: cambios morfológicos y anomalías térmicas`,
      PERIODO: textoPeriodo(desde, hasta),
      VOLCAN: nombre,
      MES: `${MESES[m - 1]} ${y}`
    };
  }

  // 24 pt, o menos para que los nombres largos quepan en una linea
  const tamanoTitulo = titulo => Math.min(24, Math.floor(1320 / titulo.length));

  function construirSlideXml(molde, volcan, desde, hasta) {
    const textos = textosLamina(volcan, desde, hasta);
    let xml = molde.replace(/sz="2400"/, `sz="${tamanoTitulo(textos.TITULO) * 100}"`);
    for (const [marca, texto] of Object.entries(textos)) {
      // split/join: un "$" en el texto no se interpreta como en replace()
      xml = xml.split(`{{${marca}}}`).join(escaparXml(texto));
    }
    const sobra = xml.match(/\{\{\w+\}\}/);
    if (sobra) throw new Error(`La plantilla trae una marca desconocida: ${sobra[0]}`);
    return xml;
  }

  // rId de la imagen con ese nombre en la lamina
  function ridImagen(slideXml, nombre) {
    for (const pic of slideXml.match(/<p:pic>[\s\S]*?<\/p:pic>/g) || []) {
      if (pic.includes(`name="${nombre}"`)) return pic.match(/r:embed="([^"]+)"/)[1];
    }
    throw new Error(`La plantilla no trae la imagen ${nombre}`);
  }

  function mapearTarget(relsXml, rid, fn) {
    return relsXml.replace(/<Relationship\s[^>]*>/g, rel =>
      rel.includes(`Id="${rid}"`) ? rel.replace(/Target="([^"]*)"/, (_, t) => `Target="${fn(t)}"`) : rel);
  }

  function construirRelsXml(slideXml, relsXml, gifRgb, gifFalsoColor) {
    const r = mapearTarget(relsXml, ridImagen(slideXml, 'GIF_RGB'), () => `../media/${gifRgb}`);
    return mapearTarget(r, ridImagen(slideXml, 'GIF_FALSO_COLOR'), () => `../media/${gifFalsoColor}`);
  }

  // Rutas dentro del zip de los GIF de relleno, para no arrastrarlos a la salida
  function gifsMolde(slideXml, relsXml) {
    const rutas = [];
    for (const n of ['GIF_RGB', 'GIF_FALSO_COLOR']) {
      mapearTarget(relsXml, ridImagen(slideXml, n), t => { rutas.push(t.replace('../', 'ppt/')); return t; });
    }
    return rutas;
  }

  const quitarRelsDeSlides = relsXml =>
    relsXml.replace(/<Relationship\s[^>]*\/relationships\/slide"[^>]*>/g, '');

  const api = { textosLamina, construirSlideXml, construirRelsXml, gifsMolde, quitarRelsDeSlides };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else raiz.PptLamina = api;
})(typeof window !== 'undefined' ? window : globalThis);
