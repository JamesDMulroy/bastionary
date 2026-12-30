export interface ThreadableMessage {
  id: string;
  messageId: string | null;
  inReplyTo: string[] | null;
  references: string[] | null;
  subject: string | null;
  receivedAt: string;
}

export interface ThreadNode {
  id: string;
  messageId: string | null;
  message: ThreadableMessage | null;
  parent: ThreadNode | null;
  children: ThreadNode[];
  depth: number;
}

interface Container {
  messageId: string | null;
  message: ThreadableMessage | null;
  parent: Container | null;
  children: Container[];
}

function normalizeSubject(s: string | null): string {
  if (!s) return "";
  let out = s;
  while (true) {
    const next = out.replace(/^\s*(re|fwd?|fw)\s*:\s*/i, "");
    if (next === out) break;
    out = next;
  }
  return out.trim().toLowerCase();
}

function isAncestor(maybeAncestor: Container, node: Container): boolean {
  let cur: Container | null = node.parent;
  while (cur) {
    if (cur === maybeAncestor) return true;
    cur = cur.parent;
  }
  return false;
}

function getOrCreate(
  idTable: Map<string, Container>,
  key: string,
  messageId: string | null,
): Container {
  const existing = idTable.get(key);
  if (existing) return existing;
  const c: Container = { messageId, message: null, parent: null, children: [] };
  idTable.set(key, c);
  return c;
}

function earliestReceivedAt(c: Container): string {
  let best = c.message ? c.message.receivedAt : "";
  for (const child of c.children) {
    const v = earliestReceivedAt(child);
    if (v && (!best || v < best)) best = v;
  }
  return best;
}

function linkParent(parent: Container, child: Container): void {
  if (child.parent === parent) return;
  if (child.parent !== null) return;
  if (parent === child) return;
  if (isAncestor(child, parent)) return;
  child.parent = parent;
  parent.children.push(child);
}

function pruneRoots(roots: Container[]): Container[] {
  const out: Container[] = [];
  for (const r of roots) {
    pruneSubtree(r);
    if (r.message === null && r.children.length === 0) continue;
    if (r.message === null && r.children.length === 1) {
      const only = r.children[0];
      if (!only) continue;
      only.parent = null;
      out.push(only);
      continue;
    }
    out.push(r);
  }
  return out;
}

function pruneSubtree(node: Container): void {
  const kept: Container[] = [];
  for (const child of node.children) {
    pruneSubtree(child);
    if (child.message === null && child.children.length === 0) {
      continue;
    }
    if (child.message === null) {
      for (const gc of child.children) {
        gc.parent = node;
        kept.push(gc);
      }
      continue;
    }
    kept.push(child);
  }
  node.children = kept;
}

function sortRecursive(c: Container): void {
  for (const child of c.children) sortRecursive(child);
  c.children.sort((a, b) => {
    const av = earliestReceivedAt(a);
    const bv = earliestReceivedAt(b);
    return av < bv ? -1 : av > bv ? 1 : 0;
  });
}

let syntheticCounter = 0;
function toThreadNode(c: Container, parent: ThreadNode | null, depth: number): ThreadNode {
  const node: ThreadNode = {
    id: c.message ? c.message.id : `empty:${++syntheticCounter}`,
    messageId: c.messageId,
    message: c.message,
    parent,
    children: [],
    depth,
  };
  for (const child of c.children) {
    node.children.push(toThreadNode(child, node, depth + 1));
  }
  return node;
}

export function threadMessages(messages: ThreadableMessage[]): ThreadNode[] {
  const idTable = new Map<string, Container>();

  for (const msg of messages) {
    const key = msg.messageId ?? `__synthetic__:${msg.id}`;
    const c = getOrCreate(idTable, key, msg.messageId);
    if (!c.message) c.message = msg;
  }

  for (const msg of messages) {
    const refs =
      msg.references && msg.references.length > 0 ? msg.references : (msg.inReplyTo ?? []);
    for (let i = 0; i < refs.length - 1; i++) {
      const left = refs[i];
      const right = refs[i + 1];
      if (!left || !right) continue;
      const a = getOrCreate(idTable, left, left);
      const b = getOrCreate(idTable, right, right);
      linkParent(a, b);
    }
    if (refs.length > 0) {
      const lastReference = refs[refs.length - 1];
      if (!lastReference) continue;
      const last = getOrCreate(idTable, lastReference, lastReference);
      const selfKey = msg.messageId ?? `__synthetic__:${msg.id}`;
      const self = idTable.get(selfKey)!;
      linkParent(last, self);
    }
  }

  let roots = [...idTable.values()].filter((c) => c.parent === null);
  roots = pruneRoots(roots);

  const bySubject = new Map<string, Container[]>();
  for (const r of roots) {
    if (!r.message) continue;
    const s = normalizeSubject(r.message.subject);
    if (!s) continue;
    const list = bySubject.get(s);
    if (list) list.push(r);
    else bySubject.set(s, [r]);
  }
  const merged = new Set<Container>();
  for (const list of bySubject.values()) {
    if (list.length < 2) continue;
    list.sort((a, b) => {
      const av = earliestReceivedAt(a);
      const bv = earliestReceivedAt(b);
      return av < bv ? -1 : av > bv ? 1 : 0;
    });
    const head = list[0];
    if (!head) continue;
    for (let i = 1; i < list.length; i++) {
      const r = list[i];
      if (!r) continue;
      r.parent = head;
      head.children.push(r);
      merged.add(r);
    }
  }
  roots = roots.filter((r) => !merged.has(r));

  for (const r of roots) sortRecursive(r);
  roots.sort((a, b) => {
    const av = earliestReceivedAt(a);
    const bv = earliestReceivedAt(b);
    return av < bv ? -1 : av > bv ? 1 : 0;
  });

  syntheticCounter = 0;
  return roots.map((r) => toThreadNode(r, null, 0));
}
