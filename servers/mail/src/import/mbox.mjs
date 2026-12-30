export function splitMbox(text) {
  const messages = [];
  let current = null;
  for (const line of text.split(/\r?\n/)) {
    if (line.startsWith("From ")) {
      current = [];
      messages.push(current);
    } else if (current) {
      current.push(line.replace(/^>(>*From )/, "$1"));
    }
  }
  return messages.map((lines) => lines.join("\r\n"));
}
