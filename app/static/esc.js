// Output escaping for the admin pages.
// escH: for text placed into HTML (element content or a quoted attribute).
// escJ: for a value placed inside a quoted string in an inline event handler.
//       Every character outside [A-Za-z0-9_.-] becomes \uXXXX, which is safe
//       in both the HTML attribute and the JavaScript string.
(function (g) {
  var MAP = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
  g.escH = function (v) {
    if (v === null || v === undefined) return '';
    return String(v).replace(/[&<>"']/g, function (c) { return MAP[c]; });
  };
  g.escJ = function (v) {
    if (v === null || v === undefined) return '';
    var s = String(v), out = '', i, c, h;
    for (i = 0; i < s.length; i++) {
      c = s.charCodeAt(i);
      if ((c >= 48 && c <= 57) || (c >= 65 && c <= 90) || (c >= 97 && c <= 122) ||
          c === 95 || c === 46 || c === 45) {
        out += s.charAt(i);
      } else {
        h = c.toString(16);
        out += '\\u' + '0000'.slice(h.length) + h;
      }
    }
    return out;
  };
})(window);
