/**
 * Bastionary Welcome — quiet civic gravitas.
 * Navy + gold + parchment. Cormorant Garamond display, Public Sans body.
 */
import { useEffect, useState } from "react";
const PILLARS = [
  { abbr: "AUTH", title: "Authenticate", body: "WebAuthn, TOTP, SAML, OIDC, magic links — every modern login factor wired through one tenant-aware engine." },
  { abbr: "ROLE", title: "Authorize", body: "Role-based and relationship-based access. Per-tenant policy, per-resource scope, every read and write logged." },
  { abbr: "AUDIT", title: "Account", body: "Hash-chained audit trail. SIEM export. Tamper-evident from first commit; you can prove the timeline." },
];
const ATTESTATIONS = [
  { code: "ISO 27001", note: "self-assessed posture; full audit pending" },
  { code: "SOC 2 T2", note: "controls in place; partner audit Q3" },
  { code: "PIPEDA", note: "Canadian processor; data resides in CAN-CENTRAL" },
  { code: "WCAG 2.2", note: "AA across hosted UI; AAA on auth paths" },
];
export default function Welcome({ onStart }: { onStart?: (kind: string) => void }) {
  const [year, setYear] = useState(2026);
  useEffect(() => { setYear(new Date().getFullYear()); }, []);
  return (
    <div className="bs-root">
      <style>{styles}</style>
      <div className="bs-paper-grain" aria-hidden />
      <header className="bs-cap">
        <div className="bs-cap-rule" aria-hidden />
        <div className="bs-cap-row">
          <div className="bs-mark">
            <svg viewBox="0 0 48 48" width="36" height="36" aria-hidden>
              <polygon points="24,4 44,16 44,36 24,44 4,36 4,16" fill="none" stroke="var(--accent, #C9A55C)" strokeWidth="1.5" />
              <polygon points="24,12 36,19 36,33 24,40 12,33 12,19" fill="var(--accent, #C9A55C)" opacity="0.18" />
              <text x="24" y="30" textAnchor="middle" fontFamily="serif" fontSize="14" fontWeight="600" fill="var(--accent, #C9A55C)">B</text>
            </svg>
            <span className="bs-mark-text">Bastionary</span>
          </div>
          <nav className="bs-nav">
            <a>Documentation</a><a>Self-host</a><a>Status</a>
            <a className="bs-nav-cta" onClick={() => onStart?.("console")}>Sign in to console →</a>
          </nav>
        </div>
        <div className="bs-cap-rule" aria-hidden />
      </header>
      <main className="bs-deed">
        <div className="bs-watermark" aria-hidden>
          <svg viewBox="0 0 200 200" width="320" height="320">
            <defs><path id="bs-circle" d="M 100 100 m -90 0 a 90 90 0 1 1 180 0 a 90 90 0 1 1 -180 0" /></defs>
            <circle cx="100" cy="100" r="96" fill="none" stroke="var(--accent, #C9A55C)" strokeWidth="0.8" />
            <circle cx="100" cy="100" r="84" fill="none" stroke="var(--accent, #C9A55C)" strokeWidth="0.4" strokeDasharray="2 4" />
            <text fontFamily="serif" fontSize="9" fill="var(--accent, #C9A55C)" letterSpacing="3" opacity="0.55">
              <textPath href="#bs-circle" startOffset="0">CONFIDENTIAL · TENANT · SOVEREIGN · {year} · CONFIDENTIAL · TENANT · SOVEREIGN · {year}</textPath>
            </text>
          </svg>
        </div>
        <div className="bs-deed-eyebrow">A CERTIFICATE OF SOVEREIGN IDENTITY</div>
        <h1 className="bs-headline">Auth that <em>your</em><br />tenants control.</h1>
        <p className="bs-deck">Bastionary is a self-hosted authentication and tenant-management backend. One service. Real factors. Honest logs. The keys never leave your infrastructure; the receipts never get sold.</p>
        <div className="bs-actions">
          <button className="bs-action bs-action--primary" onClick={() => onStart?.("issue")}>Issue a tenant key</button>
          <button className="bs-action bs-action--secondary" onClick={() => onStart?.("docs")}>Read the spec</button>
          <a className="bs-action bs-action--quiet" onClick={() => onStart?.("source")}>View source on Git</a>
        </div>
        <section className="bs-pillars">
          {PILLARS.map((p, i) => (
            <article key={p.abbr} className="bs-pillar" onClick={() => onStart?.(p.abbr)}>
              <div className="bs-pillar-head">
                <span className="bs-pillar-num">{String(i + 1).padStart(2, "0")}</span>
                <span className="bs-pillar-abbr">{p.abbr}</span>
              </div>
              <h3 className="bs-pillar-title">{p.title}</h3>
              <p className="bs-pillar-body">{p.body}</p>
              <div className="bs-pillar-rule" aria-hidden />
            </article>
          ))}
        </section>
        <section className="bs-attest">
          <div className="bs-attest-head">
            <span className="bs-attest-title">Attestations</span>
            <span className="bs-attest-meta">on file with the postmaster</span>
          </div>
          <ul className="bs-attest-list">
            {ATTESTATIONS.map((a) => (
              <li key={a.code} className="bs-attest-row">
                <span className="bs-attest-seal" aria-hidden>
                  <svg viewBox="0 0 32 32" width="22" height="22">
                    <circle cx="16" cy="16" r="14" fill="none" stroke="var(--accent, #C9A55C)" strokeWidth="1" strokeDasharray="2 1.6" />
                    <path d="M 11 16 l 3 3 l 7 -7" fill="none" stroke="var(--accent, #C9A55C)" strokeWidth="1.6" strokeLinecap="round" />
                  </svg>
                </span>
                <span className="bs-attest-code">{a.code}</span>
                <span className="bs-attest-note">{a.note}</span>
              </li>
            ))}
          </ul>
        </section>
        <footer className="bs-foot">
          <span className="bs-foot-l">Issued at port 8000 · resides on tenant infrastructure</span>
          <span className="bs-foot-glyph" aria-hidden>· · ·</span>
          <span className="bs-foot-r">Signed under common law of self-hosting · {year}</span>
        </footer>
      </main>
    </div>
  );
}
const styles = `
.bs-root { position: relative; min-height: 100vh; width: 100%; background: var(--bg, #0F1A2E); color: var(--fg, #F0E8D0); font-family: var(--font-body, 'Public Sans', system-ui, sans-serif); overflow: hidden; }
.bs-paper-grain { position: absolute; inset: 0; pointer-events: none; opacity: 0.55; mix-blend-mode: overlay; background-image: radial-gradient(1100px 600px at 50% 0%, rgba(201, 165, 92, 0.10), transparent 70%), radial-gradient(800px 400px at 100% 100%, rgba(30, 58, 95, 0.4), transparent 70%); }
.bs-cap { position: relative; z-index: 2; padding: 24px clamp(28px, 5vw, 80px); }
.bs-cap-rule { height: 2px; background: var(--accent, #C9A55C); position: relative; }
.bs-cap-row { display: flex; align-items: center; justify-content: space-between; padding: 14px 0; }
.bs-mark { display: inline-flex; align-items: center; gap: 14px; }
.bs-mark-text { font-family: var(--font-display, 'Cormorant Garamond', Georgia, serif); font-size: 26px; font-weight: 600; letter-spacing: -0.005em; }
.bs-nav { display: inline-flex; align-items: center; gap: 22px; font-size: 14px; color: var(--muted, #8090A8); }
.bs-nav a { cursor: pointer; transition: color 120ms; }
.bs-nav a:hover { color: var(--accent, #C9A55C); }
.bs-nav-cta { color: var(--accent, #C9A55C) !important; font-weight: 600; }
.bs-deed { position: relative; z-index: 2; padding: 40px clamp(28px, 6vw, 96px) 64px; max-width: 1200px; margin: 0 auto; }
.bs-watermark { position: absolute; top: 80px; right: 60px; opacity: 0.35; pointer-events: none; }
.bs-deed-eyebrow { font-family: var(--font-mono, monospace); font-size: 11px; letter-spacing: 0.4em; color: var(--accent, #C9A55C); margin-bottom: 22px; display: inline-block; padding-bottom: 6px; border-bottom: 1px solid rgba(201, 165, 92, 0.4); }
.bs-headline { font-family: var(--font-display, 'Cormorant Garamond', Georgia, serif); font-weight: 500; font-size: clamp(54px, 8vw, 124px); line-height: 1.02; letter-spacing: -0.02em; margin: 0 0 28px; max-width: 14ch; }
.bs-headline em { color: var(--accent, #C9A55C); font-style: italic; }
.bs-deck { font-size: 19px; line-height: 1.62; opacity: 0.9; max-width: 60ch; margin: 0 0 36px; }
.bs-actions { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; margin: 0 0 80px; }
.bs-action { font-family: var(--font-display, 'Cormorant Garamond', serif); font-size: 18px; cursor: pointer; padding: 14px 26px; border-radius: var(--radius, 4px); border: 1.5px solid var(--accent, #C9A55C); background: transparent; color: var(--accent, #C9A55C); transition: background 160ms, color 160ms; }
.bs-action--primary { background: var(--accent, #C9A55C); color: var(--bg, #0F1A2E); font-weight: 600; }
.bs-action--primary:hover { background: var(--fg, #F0E8D0); border-color: var(--fg); color: var(--bg); }
.bs-action--secondary:hover { background: rgba(201, 165, 92, 0.12); }
.bs-action--quiet { border-color: transparent; padding-left: 4px; padding-right: 4px; color: var(--muted, #8090A8); font-size: 16px; }
.bs-action--quiet:hover { color: var(--accent, #C9A55C); }
.bs-pillars { display: grid; grid-template-columns: repeat(3, 1fr); gap: 28px; margin-bottom: 80px; }
.bs-pillar { position: relative; padding: 32px 28px 32px 0; cursor: pointer; }
.bs-pillar:not(:last-child) { border-right: 1px solid rgba(201, 165, 92, 0.22); padding-right: 28px; }
.bs-pillar-head { display: flex; align-items: baseline; gap: 14px; margin-bottom: 12px; }
.bs-pillar-num { font-family: var(--font-mono, monospace); font-size: 11px; color: var(--muted, #8090A8); letter-spacing: 0.18em; }
.bs-pillar-abbr { font-family: var(--font-mono, monospace); font-size: 11px; color: var(--accent, #C9A55C); letter-spacing: 0.34em; }
.bs-pillar-title { font-family: var(--font-display); font-size: 32px; font-weight: 500; margin: 0 0 14px; color: var(--fg); }
.bs-pillar-body { font-size: 15px; line-height: 1.6; opacity: 0.82; margin: 0; max-width: 30ch; }
.bs-pillar-rule { width: 32px; height: 2px; background: var(--accent, #C9A55C); margin-top: 22px; transition: width 240ms; }
.bs-pillar:hover .bs-pillar-rule { width: 80px; }
.bs-attest { border-top: 1px solid rgba(201, 165, 92, 0.32); border-bottom: 1px solid rgba(201, 165, 92, 0.32); padding: 24px 0; margin-bottom: 48px; }
.bs-attest-head { display: flex; align-items: baseline; justify-content: space-between; margin-bottom: 14px; }
.bs-attest-title { font-family: var(--font-display); font-style: italic; font-size: 22px; color: var(--accent, #C9A55C); }
.bs-attest-meta { font-family: var(--font-mono); font-size: 11px; letter-spacing: 0.2em; color: var(--muted, #8090A8); text-transform: uppercase; }
.bs-attest-list { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px 32px; }
.bs-attest-row { display: grid; grid-template-columns: 32px 100px 1fr; gap: 12px; align-items: center; padding: 8px 0; border-bottom: 1px dashed rgba(201, 165, 92, 0.2); }
.bs-attest-code { font-family: var(--font-mono, monospace); font-size: 12px; letter-spacing: 0.12em; color: var(--accent, #C9A55C); }
.bs-attest-note { font-size: 13px; opacity: 0.75; }
.bs-foot { display: flex; align-items: center; gap: 18px; justify-content: space-between; font-family: var(--font-display, serif); font-style: italic; font-size: 13px; color: var(--muted, #8090A8); }
.bs-foot-glyph { color: var(--accent, #C9A55C); font-style: normal; font-size: 18px; letter-spacing: 0.4em; }
@media (max-width: 920px) { .bs-pillars { grid-template-columns: 1fr; } .bs-pillar:not(:last-child) { border-right: 0; border-bottom: 1px solid rgba(201, 165, 92, 0.22); padding-right: 0; padding-bottom: 32px; } .bs-attest-list { grid-template-columns: 1fr; } .bs-watermark { display: none; } }
`;
