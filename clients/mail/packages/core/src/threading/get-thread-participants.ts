// getThreadParticipants.ts
// @flow

// @ts-check

// @ts-ignore
import { extractParticipants } from "@jwz/email-threading/email-threading";
// @ts-ignore
import type { JMAP } from "@jwz/exchange";
// @ts-ignore
import type { ThreadParticipant } from "../model/thread-participant";

// @ts-ignore
export function getThreadParticipants(thread: JMAP.Thread): ThreadParticipant[] {
  // @ts-ignore
  return extractParticipants(thread);
}
