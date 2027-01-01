// Saves Photoshop's Select Subject result as a black and white JPEG, for backdrop cleanup outside Photoshop.
(function () {
  var s2t = stringIDToTypeID, NO = DialogModes.NO, dd = app.displayDialogs, hs = app.preferences.numberOfHistoryStates, doc;
  app.displayDialogs = NO; app.preferences.numberOfHistoryStates = 2;
  try {
    doc = app.open(File(JOB.input)); doc.bitsPerChannel = BitsPerChannelType.EIGHT;
    var a = new ActionDescriptor(); a.putBoolean(s2t("sampleAllLayers"), false); executeAction(s2t("autoCutout"), a, NO);
    var k = new SolidColor(), w = new SolidColor(); k.rgb.hexValue = "000000"; w.rgb.hexValue = "FFFFFF";
    var ch = doc.channels.add(); doc.selection.store(ch); doc.activeChannels = doc.componentChannels; doc.selection.deselect();
    doc.selection.selectAll(); doc.selection.fill(k); doc.selection.load(ch); doc.selection.fill(w); doc.selection.deselect(); ch.remove(); doc.flatten();
    var j = new JPEGSaveOptions(); j.quality = 11; doc.saveAs(File(JOB.jpg), j, true, Extension.LOWERCASE);
    return "ok mask";
  } catch (err) { return "ERROR " + err + " line " + err.line; }
  finally { try { doc.close(SaveOptions.DONOTSAVECHANGES); } catch (x) {} app.displayDialogs = dd; app.preferences.numberOfHistoryStates = hs; }
})();
