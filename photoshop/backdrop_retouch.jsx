// Studio backdrop retouch for Photoshop. Run it through run.py, which defines JOB.
// The original pixels stay as the base: real paper texture and real shadows are
// kept, and every step is optional. All coordinates are pixels in the input file.
(function () {
  var s2t = stringIDToTypeID, c2t = charIDToTypeID, NO = DialogModes.NO, log = [], t0 = new Date();
  function done(m) { app.purge(PurgeTarget.HISTORYCACHES); log.push(m + "@" + Math.round((new Date() - t0) / 1000) + "s"); }
  function box(l, t, r, b) { return [[l, t], [r, t], [r, b], [l, b]]; }
  function copyUp() { executeAction(c2t("CpTL"), undefined, NO); return app.activeDocument.activeLayer; }
  function maskFromSelection() {
    var d = new ActionDescriptor(), r = new ActionReference();
    d.putClass(c2t("Nw  "), c2t("Chnl"));
    r.putEnumerated(c2t("Chnl"), c2t("Chnl"), c2t("Msk "));
    d.putReference(c2t("At  "), r);
    d.putEnumerated(c2t("Usng"), c2t("UsrM"), c2t("RvlS"));
    executeAction(c2t("Mk  "), d, NO);
    doc.selection.deselect();
  }
  // Mirror the band y0..y1 so it starts at `edge` and runs up (or down) from it.
  function mirror(layer, y0, y1, edge, up, scale) {
    doc.activeLayer = layer; sel.select(box(0, y0, W, y1));
    var m = copyUp(); m.resize(100, -(scale || 100), AnchorPosition.MIDDLECENTER);
    var b = m.bounds; m.translate(0, up ? edge - b[3].as("px") : edge - b[1].as("px"));
    sel.deselect(); return m.merge();
  }
  // Local Content-Aware Fill (not Generative Fill, uses no credits).
  function contentAwareFill() {
    var d = new ActionDescriptor();
    d.putEnumerated(c2t("Usng"), c2t("FlCn"), s2t("contentAware"));
    d.putUnitDouble(c2t("Opct"), c2t("#Prc"), 100); d.putEnumerated(c2t("Md  "), c2t("BlnM"), c2t("Nrml"));
    executeAction(c2t("Fl  "), d, NO);
  }
  function shifted(poly) { var p = [], i; for (i = 0; i < poly.length; i++) p.push([poly[i][0] - ox, poly[i][1] - oy]); return p; }
  function bounds(polys, pad) {
    var l = 1e9, t = 1e9, r = 0, b = 0, i, j;
    for (i = 0; i < polys.length; i++) for (j = 0; j < polys[i].length; j++) { l = Math.min(l, polys[i][j][0]); t = Math.min(t, polys[i][j][1]); r = Math.max(r, polys[i][j][0]); b = Math.max(b, polys[i][j][1]); }
    return box(l - pad - ox, t - pad - oy, r + pad - ox, b + pad - oy);
  }
  function ellipse(a) {
    var p = [], i, t;
    for (i = 0; i < 40; i++) { t = i * Math.PI / 20; p.push([a[0] - ox + a[2] * Math.cos(t), a[1] - oy + a[3] * Math.sin(t)]); }
    return p;
  }
  function saveChannel(name) { var c = doc.channels.add(); c.name = name; sel.store(c); doc.activeChannels = doc.componentChannels; sel.deselect(); return c; }

  var ru = app.preferences.rulerUnits, dd = app.displayDialogs, hs = app.preferences.numberOfHistoryStates;
  app.preferences.rulerUnits = Units.PIXELS; app.displayDialogs = NO; app.preferences.numberOfHistoryStates = 2;
  var doc, sel, W, H, ox = 0, oy = 0;
  try {
    doc = app.open(File(JOB.input)); sel = doc.selection; W = doc.width.as("px"); H = doc.height.as("px");
    if (doc.activeLayer.isBackgroundLayer) doc.activeLayer.isBackgroundLayer = false;
    var base = doc.activeLayer, o;
    var a = new ActionDescriptor(); a.putBoolean(s2t("sampleAllLayers"), false); executeAction(s2t("autoCutout"), a, NO);
    var subject = saveChannel("subject");

    // Repeat the mirror until it reaches the top, so a short clean band can cover a full frame.
    if (o = JOB.roll) for (var edge = o.seam, bh = o.band_to - o.seam; edge > 0; edge -= bh - 2) base = mirror(base, edge, edge + bh, edge, true);
    // Heal marks first, so the floor extension does not copy them.
    if (o = JOB.heal) for (var hi = 0; hi < o.length; hi++) {
      doc.activeLayer = base; sel.select(box(o[hi][0], o[hi][1], o[hi][2], o[hi][3])); sel.feather(6); contentAwareFill(); sel.deselect();
    }
    // Copy clean floor or wall over a bad area: [source l, t, r, b, destination l, flip, feather].
    if (o = JOB.patch) for (var pi = 0; pi < o.length; pi++) {
      doc.activeLayer = base; sel.select(box(o[pi][0], o[pi][1], o[pi][2], o[pi][3])); sel.feather(o[pi][6] || 50); var pt = copyUp();
      var mid = (o[pi][0] + o[pi][2]) / 2;
      if (o[pi][5]) pt.resize(-100, 100, AnchorPosition.MIDDLECENTER);
      pt.translate(o[pi][4] + (o[pi][2] - o[pi][0]) / 2 - mid, 0); base = pt.merge();
    }
    if (o = JOB.extend_bottom) {
      doc.resizeCanvas(W, H + o.px, AnchorPosition.TOPCENTER);
      if (o.band) base = mirror(base, H - 2 - o.band, H - 2, H - 2, false, Math.ceil((o.px + 2) / o.band * 100) + 1);
      else { doc.activeLayer = base; sel.select(box(0, H - 6, W, H + o.px)); contentAwareFill(); sel.deselect(); }
    }
    base.name = "Photo (real backdrop and floor)";
    if (o = JOB.crop) { doc.crop(o); ox = o[0]; oy = o[1]; }
    W = doc.width.as("px"); H = doc.height.as("px");
    if (o = JOB.extend_sides) {
      doc.resizeCanvas(W + 2 * o, H, AnchorPosition.MIDDLECENTER); ox -= o;
      // Stretch the outer 800 px of plain backdrop; a mirrored strip leaves a visible symmetric pattern.
      for (var si = 0; si < 2; si++) {
        doc.activeLayer = base; sel.select(si ? box(W + o - 800, 0, W + o, H) : box(o, 0, o + 800, H)); var sd = copyUp();
        sd.resize((800 + o) / 8 + 0.2, 100, si ? AnchorPosition.MIDDLELEFT : AnchorPosition.MIDDLERIGHT); base = sd.merge();
      }
      sel.load(subject); sel.select(box(o, 0, W + o, H), SelectionType.INTERSECT); sel.store(subject, SelectionType.REPLACE); sel.deselect();
      W += 2 * o;
    }
    done("base");

    sel.load(subject); sel.expand(14); sel.feather(8); sel.invert(); var around = saveChannel("not subject");
    var top = base;
    if (o = JOB.scuffs) {
      var y = o.floor_top - oy;
      doc.activeLayer = base; sel.select(box(0, y - 300, W, H)); var fl = copyUp(); fl.name = "Scuffs softened";
      fl.applyMedianNoise(o.radius); fl.applyAddNoise(o.noise, NoiseDistribution.GAUSSIAN, true); fl.opacity = o.opacity;
      doc.activeLayer = fl; sel.select(box(-800, y, W + 800, H + 800)); sel.feather(120); sel.load(around, SelectionType.INTERSECT);
      maskFromSelection(); top = fl; done("scuffs");
    }
    if (o = JOB.dark_side_lift) {
      var lift = base.duplicate(); lift.name = "Dark side lift"; lift.blendMode = BlendMode.SCREEN; lift.opacity = o.opacity;
      doc.activeLayer = lift; sel.select(box(o.box[0] - ox, o.box[1] - oy, o.box[2] - ox, o.box[3] - oy)); sel.feather(700); sel.load(around, SelectionType.INTERSECT);
      maskFromSelection(); done("lift");
    }
    doc.activeLayer = base; sel.load(subject); sel.feather(1.5); var subj = copyUp(); subj.name = "Subject"; subj.move(top === base ? doc.layers[0] : top, ElementPlacement.PLACEBEFORE);
    if (JOB.subject_lift) subj.adjustCurves([[0, 0], [110, 110 + JOB.subject_lift], [255, 255]]);
    if (o = JOB.soften_lines) {
      // Lighten blend: only the dark creases are lifted, so pores and highlights stay.
      doc.activeLayer = subj; sel.select(bounds(o.areas, o.blur * 6)); var sl = copyUp(); sl.name = "Lines softened";
      sl.applyGaussianBlur(o.blur); sl.blendMode = BlendMode.LIGHTEN; sl.opacity = o.opacity; doc.activeLayer = sl;
      for (var q = 0; q < o.areas.length; q++) sel.select(shifted(o.areas[q]), q ? SelectionType.EXTEND : SelectionType.REPLACE);
      for (q = 0; q < o.keep.length; q++) sel.select(shifted(o.keep[q]), SelectionType.DIMINISH);
      sel.feather(o.feather); var sk = saveChannel("lines"); sel.load(subject); sel.contract(12); sel.load(sk, SelectionType.INTERSECT); maskFromSelection(); sk.remove();
      doc.activeChannels = doc.componentChannels;
    }
    if (o = JOB.shine) {
      var l = 1e9, t = 1e9, r = 0, b = 0, i, e;
      for (i = 0; i < o.areas.length; i++) { e = o.areas[i]; l = Math.min(l, e[0] - e[2]); t = Math.min(t, e[1] - e[3]); r = Math.max(r, e[0] + e[2]); b = Math.max(b, e[1] + e[3]); }
      doc.activeLayer = subj; sel.select(box(l - 300 - ox, t - 300 - oy, r + 300 - ox, b + 300 - oy)); var sh = copyUp(); sh.name = "Shine control";
      sh.applyGaussianBlur(o.blur || 50); sh.blendMode = BlendMode.DARKEN; sh.opacity = o.opacity; doc.activeLayer = sh;
      for (i = 0; i < o.areas.length; i++) sel.select(ellipse(o.areas[i]), i ? SelectionType.EXTEND : SelectionType.REPLACE);
      sel.feather(o.feather || 28); maskFromSelection();
    }
    if (o = JOB.contact_shadow) {
      var cs = doc.artLayers.add(); cs.name = "Contact shadow"; cs.move(subj, ElementPlacement.PLACEAFTER); doc.activeLayer = cs;
      sel.load(subject); sel.select(box(0, o.top - oy, W, H), SelectionType.INTERSECT);
      var k = new SolidColor(); k.rgb.red = 0; k.rgb.green = 6; k.rgb.blue = 18; sel.fill(k); sel.deselect();
      cs.translate(0, 10); cs.applyGaussianBlur(9); cs.blendMode = BlendMode.MULTIPLY; cs.opacity = o.opacity;
    }
    around.remove(); done("subject");

    var f = doc.duplicate("flat", true); f.bitsPerChannel = BitsPerChannelType.EIGHT;
    try { f.channels.getByName("subject").remove(); } catch (x) {}
    var j = new JPEGSaveOptions(); j.quality = 12; j.embedColorProfile = true;
    f.saveAs(File(JOB.jpg), j, true, Extension.LOWERCASE); f.close(SaveOptions.DONOTSAVECHANGES);
    if (JOB.psd) { var p = new PhotoshopSaveOptions(); p.layers = true; p.alphaChannels = true; p.embedColorProfile = true; doc.saveAs(File(JOB.psd), p, true, Extension.LOWERCASE); }
    done("saved"); return "ok " + log.join(" ");
  } catch (err) { return "ERROR " + err + " line " + err.line + " | " + log.join(" "); }
  finally {
    try { doc.close(SaveOptions.DONOTSAVECHANGES); } catch (x) {}
    app.preferences.numberOfHistoryStates = hs; app.preferences.rulerUnits = ru; app.displayDialogs = dd;
  }
})();
