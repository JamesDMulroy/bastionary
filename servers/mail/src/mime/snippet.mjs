const ENTITIES = {
  "&lt;": "<",
  "&gt;": ">",
  "&quot;": '"',
  "&#39;": "'",
  "&nbsp;": " ",
};

function decodeEntities(text) {
  return text
    .replace(/&(?:lt|gt|quot|nbsp|#39);/g, (m) => ENTITIES[m])
    .replace(/&amp;/g, "&");
}

function dropQuotesAndSignature(text) {
  const kept = [];
  for (const line of text.split(/\r?\n/)) {
    if (line === "-- ") break;
    if (line.trimStart().startsWith(">")) continue;
    kept.push(line);
  }
  return kept.join("\n");
}

export function makeSnippet(text, max = 140) {
  if (text === null || text === undefined) return "";
  let s = String(text)
    .replace(/<style\b[^>]*>[\s\S]*?<\/style\s*>/gi, " ")
    .replace(/<script\b[^>]*>[\s\S]*?<\/script\s*>/gi, " ")
    .replace(/<[^>]*>/g, " ");
  s = dropQuotesAndSignature(s);
  s = decodeEntities(s).replace(/\s+/g, " ").trim();
  if (s.length <= max) return s;
  const head = s.slice(0, max - 1);
  const cut = head.lastIndexOf(" ");
  return (cut > 0 ? head.slice(0, cut) : head) + "…";
}
