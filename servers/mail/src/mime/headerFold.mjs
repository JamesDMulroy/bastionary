export function foldHeader(name, value, limit = 78) {
  const tokens = `${name}: ${value}`.split(/[ \t]+/).filter((t) => t.length > 0);
  const lines = [];
  let line = tokens[0] ?? "";
  for (const token of tokens.slice(1)) {
    if (line.length + 1 + token.length > limit) {
      lines.push(line);
      line = ` ${token}`;
    } else {
      line += ` ${token}`;
    }
  }
  lines.push(line);
  return lines.join("\r\n");
}

export function unfoldHeader(text) {
  return text.replace(/\r\n[ \t]+/g, " ");
}
