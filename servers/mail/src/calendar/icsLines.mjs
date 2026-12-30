function unfold(text) {
  return text.replace(/\r?\n[ \t]/g, "");
}

function unescapeValue(value) {
  return value.replace(/\\([nN,;\\])/g, (_, c) => (c === "n" || c === "N" ? "\n" : c));
}

// Splits on `sep` outside double quotes; with stopAtFirst, returns [head, rest].
function splitOutsideQuotes(str, sep, stopAtFirst) {
  const parts = [];
  let inQuotes = false;
  let start = 0;
  for (let i = 0; i < str.length; i++) {
    const ch = str[i];
    if (ch === '"') {
      inQuotes = !inQuotes;
    } else if (ch === sep && !inQuotes) {
      parts.push(str.slice(start, i));
      start = i + 1;
      if (stopAtFirst) break;
    }
  }
  parts.push(str.slice(start));
  return parts;
}

export function parseContentLines(text) {
  const result = [];
  for (const raw of unfold(String(text)).split(/\r?\n/)) {
    if (raw === "") continue;
    const split = splitOutsideQuotes(raw, ":", true);
    if (split.length < 2) continue;
    const [head, ...valueParts] = split;
    const [rawName, ...rawParams] = splitOutsideQuotes(head, ";", false);
    const params = {};
    for (const p of rawParams) {
      const eq = p.indexOf("=");
      if (eq < 0) continue;
      const key = p.slice(0, eq).trim().toUpperCase();
      params[key] = p.slice(eq + 1).replace(/^"(.*)"$/, "$1");
    }
    result.push({
      name: rawName.trim().toUpperCase(),
      params,
      value: unescapeValue(valueParts.join(":")),
    });
  }
  return result;
}
