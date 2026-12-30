/**
 * Spam classifier — heuristic Bayesian-style scoring for inbound mail.
 *
 * Pure TS, no I/O, no deps. Designed to feed into BastionaryMail's
 * filtering pipeline; numeric output normalized to 0-100.
 */

export type SpamScoreInput = {
  fromAddr: string;
  subject: string;
  body: string;
  headers: Record<string, string>;
  recipientCount: number;
};

export type SpamScoreOutput = {
  score: number; // 0-100
  confidence: number; // 0-1
  reasons: string[];
  classification: "ham" | "likely-ham" | "unsure" | "likely-spam" | "spam";
};

/**
 * ~80 well-known spam keywords. Lowercase; matched case-insensitively.
 * Covers classic vectors: pharma, finance scams, lottery, urgency, CTAs.
 */
export function commonSpamKeywords(): string[] {
  return [
    "free",
    "free!",
    "100% free",
    "risk free",
    "no risk",
    "no obligation",
    "no cost",
    "viagra",
    "cialis",
    "levitra",
    "pharmacy",
    "prescription",
    "meds",
    "lottery",
    "winner",
    "you have won",
    "congratulations you",
    "claim your prize",
    "prize",
    "jackpot",
    "casino",
    "bet now",
    "urgent action",
    "urgent response",
    "act now",
    "act immediately",
    "limited time",
    "limited offer",
    "expires today",
    "expires soon",
    "click here",
    "click below",
    "click now",
    "open immediately",
    "buy now",
    "order now",
    "subscribe now",
    "sign up free",
    "cheap",
    "discount",
    "lowest price",
    "best price",
    "save big",
    "save up to",
    "make money",
    "earn money",
    "extra cash",
    "extra income",
    "work from home",
    "be your own boss",
    "passive income",
    "guaranteed income",
    "investment opportunity",
    "double your",
    "increase sales",
    "increase traffic",
    "wire transfer",
    "bank transfer",
    "western union",
    "moneygram",
    "bitcoin investment",
    "crypto investment",
    "nigerian prince",
    "next of kin",
    "beneficiary",
    "inheritance",
    "unclaimed funds",
    "tax refund",
    "irs notice",
    "social security",
    "verify your account",
    "confirm your account",
    "account suspended",
    "account locked",
    "password expires",
    "reset your password",
    "weight loss",
    "lose weight fast",
    "miracle cure",
    "anti-aging",
    "enlarge",
    "satisfaction guaranteed",
    "money back guarantee",
    "this is not spam",
    "not spam",
    "remove yourself",
    "unsubscribe below",
    "dear friend",
    "dear winner",
    "dear beneficiary",
  ];
}

/**
 * Extract structural features from the message body. No regex parsing of
 * full HTML — heuristic counts only.
 */
export function extractSpamFeatures(body: string): {
  keywordHits: string[];
  capsRatio: number;
  linkCount: number;
  htmlOnly: boolean;
} {
  const lower = body.toLowerCase();
  const kw = commonSpamKeywords();
  const hits: string[] = [];
  for (const k of kw) {
    if (lower.includes(k)) hits.push(k);
  }

  // Caps ratio across alpha chars in the body
  let alpha = 0;
  let caps = 0;
  for (let i = 0; i < body.length; i++) {
    const c = body.charCodeAt(i);
    const isUpper = c >= 65 && c <= 90;
    const isLower = c >= 97 && c <= 122;
    if (isUpper || isLower) alpha++;
    if (isUpper) caps++;
  }
  const capsRatio = alpha === 0 ? 0 : caps / alpha;

  // Link count — http(s) and href= occurrences
  const httpMatches = body.match(/https?:\/\//gi);
  const hrefMatches = body.match(/href\s*=/gi);
  const linkCount = Math.max(
    httpMatches ? httpMatches.length : 0,
    hrefMatches ? hrefMatches.length : 0,
  );

  // HTML-only heuristic: contains tags AND tag chars dominate
  const tagCount = (body.match(/<[a-zA-Z!\/][^>]*>/g) || []).length;
  const htmlOnly = tagCount > 0 && tagCount * 20 > body.length;

  return { keywordHits: hits, capsRatio, linkCount, htmlOnly };
}

/**
 * Subject-line caps ratio — a separate signal from body caps.
 */
function subjectCapsRatio(subject: string): number {
  let alpha = 0;
  let caps = 0;
  for (let i = 0; i < subject.length; i++) {
    const c = subject.charCodeAt(i);
    const isUpper = c >= 65 && c <= 90;
    const isLower = c >= 97 && c <= 122;
    if (isUpper || isLower) alpha++;
    if (isUpper) caps++;
  }
  return alpha === 0 ? 0 : caps / alpha;
}

/**
 * Domain reputation heuristic. Common business TLDs (.com/.org/.net/.edu/
 * .gov + major ccTLDs) score better than novelty/abuse-prone TLDs that
 * dominate spam corpora (.xyz, .top, .click, .work, .loan, .gq, .tk).
 *
 * Returns positive number = penalty, 0 = neutral.
 */
function tldPenalty(fromAddr: string): { penalty: number; tld: string } {
  const at = fromAddr.lastIndexOf("@");
  if (at < 0) return { penalty: 6, tld: "" };
  const domain = fromAddr
    .slice(at + 1)
    .toLowerCase()
    .trim();
  const dot = domain.lastIndexOf(".");
  if (dot < 0) return { penalty: 6, tld: "" };
  const tld = domain.slice(dot + 1);

  const trusted = new Set([
    "com",
    "org",
    "net",
    "edu",
    "gov",
    "mil",
    "io",
    "co",
    "us",
    "uk",
    "de",
    "fr",
    "ca",
    "au",
    "jp",
    "nl",
    "se",
    "no",
    "fi",
    "ch",
    "es",
    "it",
  ]);
  const abusive = new Set([
    "xyz",
    "top",
    "click",
    "work",
    "loan",
    "gq",
    "tk",
    "ml",
    "cf",
    "pw",
    "biz",
    "rest",
    "country",
    "kim",
    "men",
    "racing",
    "win",
  ]);

  if (abusive.has(tld)) return { penalty: 12, tld };
  if (trusted.has(tld)) return { penalty: 0, tld };
  return { penalty: 4, tld };
}

/**
 * Score an inbound message. Output score 0-100 where 100 = certain spam.
 * Confidence reflects how many independent signals fired.
 */
export function scoreSpam(input: SpamScoreInput): SpamScoreOutput {
  const reasons: string[] = [];
  let score = 0;
  let signals = 0;

  // Body features
  const feat = extractSpamFeatures(input.body);
  if (feat.keywordHits.length > 0) {
    const add = Math.min(40, feat.keywordHits.length * 5);
    score += add;
    signals++;
    reasons.push(
      `Body matched ${feat.keywordHits.length} spam keyword(s): ${feat.keywordHits
        .slice(0, 5)
        .join(", ")}`,
    );
  }

  if (feat.capsRatio > 0.5 && input.body.length > 40) {
    score += 8;
    signals++;
    reasons.push(`Body caps ratio ${(feat.capsRatio * 100).toFixed(0)}%`);
  }

  if (feat.linkCount >= 5) {
    score += Math.min(15, feat.linkCount);
    signals++;
    reasons.push(`Excessive links (${feat.linkCount})`);
  }

  if (feat.htmlOnly) {
    score += 5;
    signals++;
    reasons.push("HTML-dominant body with no plaintext alternative");
  }

  // Subject features
  const subjCaps = subjectCapsRatio(input.subject);
  if (subjCaps > 0.6 && input.subject.length > 8) {
    score += 10;
    signals++;
    reasons.push(`Subject mostly uppercase (${(subjCaps * 100).toFixed(0)}%)`);
  }
  const subjLower = input.subject.toLowerCase();
  const subjKwHits = commonSpamKeywords().filter((k) => subjLower.includes(k));
  if (subjKwHits.length > 0) {
    score += Math.min(20, subjKwHits.length * 8);
    signals++;
    reasons.push(`Subject matched spam keyword(s): ${subjKwHits.slice(0, 3).join(", ")}`);
  }

  // Sender domain reputation
  const tldInfo = tldPenalty(input.fromAddr);
  if (tldInfo.penalty > 0) {
    score += tldInfo.penalty;
    signals++;
    reasons.push(
      tldInfo.tld
        ? `Sender TLD .${tldInfo.tld} has elevated spam reputation`
        : "Sender address malformed",
    );
  }

  // Standard header presence (case-insensitive lookup)
  const lcHeaders: Record<string, string> = {};
  for (const k of Object.keys(input.headers)) lcHeaders[k.toLowerCase()] = input.headers[k];
  if (!lcHeaders.received) {
    score += 12;
    signals++;
    reasons.push("Missing Received header");
  }
  if (!lcHeaders["message-id"]) {
    score += 10;
    signals++;
    reasons.push("Missing Message-ID header");
  }
  if (!lcHeaders.date) {
    score += 4;
    signals++;
    reasons.push("Missing Date header");
  }

  // Recipient bombing
  if (input.recipientCount >= 50) {
    score += 15;
    signals++;
    reasons.push(`Excessive recipient count (${input.recipientCount})`);
  } else if (input.recipientCount >= 20) {
    score += 8;
    signals++;
    reasons.push(`Elevated recipient count (${input.recipientCount})`);
  }

  if (score > 100) score = 100;
  if (score < 0) score = 0;

  // Confidence: more independent signals → higher confidence in the score.
  // Saturates around 6 signals.
  const confidence = Math.min(1, signals / 6);

  let classification: SpamScoreOutput["classification"];
  if (score >= 80) classification = "spam";
  else if (score >= 55) classification = "likely-spam";
  else if (score >= 35) classification = "unsure";
  else if (score >= 15) classification = "likely-ham";
  else classification = "ham";

  return { score, confidence, reasons, classification };
}
