"use client";

import { useEffect, useState } from "react";

type ApiRule = {
  id: string;
  name: string;
  enabled: boolean;
  priority: number;
  actions: { kind: string }[];
};

type RulesStatus = "loading" | "ready" | "error" | "unauthorized";

export function RulesList() {
  const [status, setStatus] = useState<RulesStatus>("loading");
  const [rules, setRules] = useState<ApiRule[]>([]);

  useEffect(() => {
    async function loadRules() {
      try {
        const res = await fetch("/api/mail/rules", { credentials: "include" });
        if (res.status === 401) {
          setStatus("unauthorized");
          return;
        }
        if (!res.ok) {
          setStatus("error");
          return;
        }
        const data = (await res.json()) as { ok: boolean; rules: ApiRule[] };
        if (!data.ok) {
          setStatus("error");
          return;
        }
        setRules(data.rules ?? []);
        setStatus("ready");
      } catch {
        setStatus("error");
      }
    }
    void loadRules();
  }, []);

  const muted = "text-sm text-[var(--bm-fg-muted)]";
  if (status === "loading") {
    return <p className={muted}>Loading rules...</p>;
  }
  if (status === "unauthorized") {
    return <p className={muted}>Sign in to manage rules.</p>;
  }
  if (status === "error") {
    return <p className={muted}>Could not load rules.</p>;
  }
  if (rules.length === 0) {
    return <p className={muted}>No rules yet.</p>;
  }

  return (
    <div className="space-y-4">
      {rules.map((rule) => <RuleCard key={rule.id} rule={rule} />)}
    </div>
  );
}

function RuleCard(props: { rule: ApiRule }) {
  const rule = props.rule;
  const cardClass =
    "flex items-center justify-between gap-4 rounded-2xl border " +
    "border-[var(--bm-border)] bg-[var(--bm-surface)] px-5 py-4";
  const badge = rule.enabled
    ? "text-xs font-semibold text-[var(--bm-accent)]"
    : "text-xs font-semibold text-[var(--bm-fg-muted)]";
  const count = rule.actions.length;
  return (
    <div className={cardClass}>
      <div className="min-w-0">
        <p className="font-semibold text-[var(--bm-fg)]">{rule.name}</p>
        <p className="mt-1 text-sm text-[var(--bm-fg-muted)]">
          {count} action{count === 1 ? "" : "s"}
        </p>
      </div>
      <span className={badge}>{rule.enabled ? "Enabled" : "Disabled"}</span>
    </div>
  );
}
