// JMAP state strings + Foo/changes delta computation — pure, deterministic.
//
// JMAP state is an opaque string to clients; we use the monotonic per-{account,type}
// version (see the state_vectors table) rendered as a decimal string. Foo/changes
// takes the client's sinceState and returns created/updated/destroyed since then,
// per RFC 8620 §5.2, collapsing the change_log so each object appears in at most one
// bucket. Correctness-critical for delta sync → hand-authored + tested.

/** version (number) -> opaque JMAP state string. */
export function encodeState(version) {
  return String(Number.isInteger(version) && version >= 0 ? version : 0);
}

/** state string -> version number, or null if it cannot be parsed (→ resync). */
export function decodeState(state) {
  if (typeof state !== "string" || !/^\d+$/.test(state)) return null;
  const n = Number(state);
  return Number.isSafeInteger(n) ? n : null;
}

/**
 * Compute a JMAP Foo/changes response from ordered change_log rows.
 *
 * @param {{objectId:string, change:'created'|'updated'|'destroyed', version:number}[]} rows
 *        ALL changes with version > sinceVersion, ascending by version.
 * @param {number} currentVersion  the type's current state version.
 * @param {number} maxChanges      cap on change_log rows consumed this call (>0).
 * @returns {{created:string[], updated:string[], destroyed:string[], newState:string, hasMoreChanges:boolean}}
 *
 * Collapse rules (per object, over the consumed window):
 *   created→…→destroyed  ⇒ omitted (client never knew it)
 *   created (+updates)   ⇒ created
 *   updated (+updates)   ⇒ updated (client already knew it)
 *   …→destroyed          ⇒ destroyed
 */
export function computeChanges(rows, currentVersion, maxChanges) {
  const cap = Number.isInteger(maxChanges) && maxChanges > 0 ? maxChanges : rows.length;
  const consumed = rows.slice(0, cap);
  const hasMoreChanges = consumed.length < rows.length;
  // newState = version we've fully caught the client up to.
  const newState = encodeState(
    hasMoreChanges ? consumed[consumed.length - 1].version : currentVersion,
  );

  // Per object: was it created within this window, and what's its final change?
  const createdInWindow = new Set();
  const finalChange = new Map(); // objectId -> 'updated' | 'destroyed' (final non-created state)
  for (const r of consumed) {
    if (r.change === "created") {
      createdInWindow.add(r.objectId);
      finalChange.delete(r.objectId);
    } else if (r.change === "destroyed") {
      finalChange.set(r.objectId, "destroyed");
    } else {
      // 'updated' — only meaningful if not already created-in-window (then it's just created)
      if (!createdInWindow.has(r.objectId) && finalChange.get(r.objectId) !== "destroyed") {
        finalChange.set(r.objectId, "updated");
      }
    }
  }

  const created = [];
  const updated = [];
  const destroyed = [];
  const seen = new Set();
  for (const r of consumed) {
    if (seen.has(r.objectId)) continue;
    seen.add(r.objectId);
    const wasCreated = createdInWindow.has(r.objectId);
    const final = finalChange.get(r.objectId);
    if (final === "destroyed") {
      // created-then-destroyed in-window → client never knew it → omit
      if (!wasCreated) destroyed.push(r.objectId);
    } else if (wasCreated) {
      created.push(r.objectId);
    } else if (final === "updated") {
      updated.push(r.objectId);
    }
  }

  return { created, updated, destroyed, newState, hasMoreChanges };
}
