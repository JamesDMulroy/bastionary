#!/usr/bin/env python3
"""Remove billing and payment code from the self-hosted export.

The self-hosted edition is free software: it ships no checkout, no payment
providers, no plans, no paid entitlements. The canonical tree has all of that,
and export_from_source.py copies whole files, so every refresh re-introduces
it. This tool applies the cuts after the copy, in a fixed order:

1. delete payment-only modules (routers, services, models, schemas, tests);
2. copy hand-written replacements from tools/strip_overrides/;
3. apply per-file text rules (settings, comments, UI pages, nav entries);
4. strip Python files with the AST: imports of removed modules, command
   registrations in removed categories, handlers and classes that depend on
   them, and elements of import lists, router tuples, __all__ and dict
   literals that name them (repeated until nothing changes);
5. repair the alembic chain: a missing revision is copied from the source
   tree, or written as a no-op revision when the source migration only
   touched payment tables or columns;
6. scan the result (``--check``) and fail on any remaining reference.

Usage:
    python tools/strip_billing.py [--src <canonical checkout>] [--check-only]
"""
from __future__ import annotations

import argparse
import ast
import re
import shutil
import sys
from pathlib import Path

# ── 1. Payment-only modules ──────────────────────────────────────────────────
# Module basenames under app/{routers,services,models,schemas}. A module with
# one of these names (and its .test.py / _schemas.py siblings, or a package
# directory of that name) is deleted, and every import of it is stripped.
BILLING_MODULES = frozenset({
    "affiliate", "affiliate_service", "billing", "billing_extended",
    "checkout_entitlement", "dunning", "dunning_api", "entitlement_claim",
    "guest_checkout", "guest_checkout_attempt", "metered", "metered_billing",
    "metered_usage", "payments", "payments_providers_service", "payments_webhook",
    "seat", "seat_billing", "seats", "stripe", "subscription",
    "subscription_lifecycle", "torqscan", "trial", "trial_management",
    "trial_reminders", "trials", "waitlist",
})
# Names that are billing only inside one package (routers.webhook is the Stripe
# webhook receiver; services.webhook_service etc. stay).
PACKAGE_ONLY = {"routers": frozenset({"webhook"})}
PACKAGES = ("routers", "services", "models", "schemas", "services/schemas")
THIRD_PARTY = frozenset({"stripe", "paddle", "paypalrestsdk", "lemonsqueezy", "coinbase_commerce"})

REAL_ADDRESS_RE = re.compile(r"app\.bastionary\.com|@bastionary\.com|@summitflux\.com|summitflux\.com")


def genericise(dest: Path) -> list[str]:
    """Replace hosted addresses with safe defaults and reject leftovers."""
    replacements = {
        "app/config.py": (
            (r'(^[ \t]*app_url\s*:\s*[^=\n]+?=\s*)"https://app\.bastionary\.com"', r'\1"http://localhost:8400"'),
            (r'(^[ \t]*smtp_from\s*:\s*[^=\n]+?=\s*)"noreply@bastionary\.com"', r'\1"noreply@example.com"'),
        ),
        "app/routers/resend_webhook.py": (
            (r"noreply@bastionary\.com", "noreply@example.com"),
            (r"support@bastionary\.com", "support@example.com"),
        ),
        "app/services/email_service.py": (
            (r'os\.environ\.get\("BASTION_CONTACT_NOTIFY_TO",\s*"james@summitflux\.com"\)', 'os.environ.get("BASTION_CONTACT_NOTIFY_TO", "")'),
        ),
    }
    log: list[str] = []
    for rel, rules in replacements.items():
        path = dest / rel
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for pattern, replacement in rules:
            text = re.sub(pattern, replacement, text, flags=re.MULTILINE)
        if rel.endswith("email_service.py") and 'recipient = os.environ.get("BASTION_CONTACT_NOTIFY_TO", "").strip()' in text:
            # Preserve the explicitly approved no-recipient guard used by the contact handler.
            pass
        if text != path.read_text(encoding="utf-8"):
            path.write_text(text, encoding="utf-8", newline="")
            log.append(f"genericised {rel}")
    robots = dest / "app/static/robots.txt"
    if robots.is_file():
        text = robots.read_text(encoding="utf-8")
        new = re.sub(r"(?m)^Sitemap: https://app\.bastionary\.com[^\r\n]*(?:\r?\n|$)", "", text)
        if new != text:
            robots.write_text(new, encoding="utf-8", newline="")
            log.append("genericised app/static/robots.txt")
    scan_roots = [dest / "app", dest / "tests", dest / "docker-compose.yml", dest / "Dockerfile"]
    for root in scan_roots:
        files = sorted(root.rglob("*") if root.is_dir() else ([root] if root.is_file() else []))
        for path in files:
            if not path.is_file():
                continue
            try:
                lines = path.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, OSError):
                continue
            rel = path.relative_to(dest).as_posix()
            for number, line in enumerate(lines, 1):
                if REAL_ADDRESS_RE.search(line):
                    raise StripError(f"real hosted address remains: {rel}:{number}: {line.strip()}")
    return log

EXTRA_REMOVE = (
    "app/alembic/versions/f402a02a2026_checkout_entitlements.py",
    "app/templates/emails/trial-expiring.html",
    "tests/integration/credit-prepaid-balance-system-db-backed-creditled.py",
    "tests/integration/downgrade-as-cancel-salvage-tier-downgrade-as-chu.py",
    "tests/integration/webhook-signature-verification-hmac-sha256-for-st.py",
)

# ── 3. Text rules (applied before the AST pass) ──────────────────────────────
_PAY_SETTING = (r"payment_provider|stripe_\w+|paddle_\w+|lemonsqueezy_\w+|paypal_\w+|"
                r"coinbase_\w+|checkout_site_origins")
_PAY_COLUMN = (r"stripe_\w+|billing_interval|payment_provider|provider_customer_id|"
               r"provider_subscription_id|provider_payment_id|default_payment_provider|"
               r"provider_ids|last_payment_failed_at")
_BILLING_PAGES = r"billing|payments|subscriptions|dunning|affiliates|seats|trials|waitlist|pricing|checkout"

# (path, pattern, replacement); patterns are MULTILINE. A rule that no longer
# matches is reported, not fatal: the canonical text may have moved on.
TEXT_RULES: tuple[tuple[str, str, str], ...] = (
    # settings
    ("app/config.py", rf"^[ \t]*(?:{_PAY_SETTING})\s*:.*\n", ""),
    ("app/config.py", r"^[ \t]*# (?:Payments\b|Stripe$|Paddle\b|Lemon Squeezy\b|PayPal$|Coinbase\b"
                      r"|Guest checkout\b|site origin its success|BASTION_CHECKOUT_SITE_ORIGINS"
                      r"|A product not listed here cannot start a guest checkout).*\n", ""),
    ("app/requirements.txt", r"^stripe\b.*\n", ""),
    ("app/requirements.txt", r"\(requests/urllib3 via stripe;", "(requests/urllib3;"),
    ("docker-compose.yml", r"^[ \t]*# Stripe\n", ""),
    ("docker-compose.yml", r"^[ \t]*(?:STRIPE|PADDLE|PAYPAL|LEMONSQUEEZY|COINBASE)_\w+:.*\n", ""),
    # ORM columns, schemas and service plumbing for payment-provider ids
    (r"app/models/license.py", rf"^[ \t]*(?:{_PAY_COLUMN})\s*:.*\n", ""),
    (r"app/models/license.py", r"^[ \t]*# (?:Generic multi-PSP|Dunning / failed-payment).*\n", ""),
    (r"app/models/license.py", r"# Subscription pause/resume", "# Pause/resume"),
    (r"app/models/product.py", rf"^[ \t]*(?:{_PAY_COLUMN})\s*:.*\n", ""),
    (r"app/schemas/license.py", rf"^[ \t]*(?:{_PAY_COLUMN})\s*:.*\n", ""),
    (r"app/schemas/product.py", rf"^[ \t]*(?:{_PAY_COLUMN})\s*:.*\n", ""),
    (r"app/services/license.py", r"^[ \t]*stripe_\w+(?:\s*:[^=\n]*=\s*None|=stripe_\w+),\n", ""),
    (r"app/services/product.py", r"^[ \t]*billing_interval(?:\s*:[^=\n]*=\s*None|=billing_interval),\n", ""),
    (r"app/services/product.py", r'"billing_interval", ', ""),
    ("app/services/config_manager.py", r',\s*"stripe_product_id": p\.stripe_product_id, "stripe_price_id": p\.stripe_price_id', ""),
    ("app/routers/keep_integration.py", r'^[ \t]*"stripe_subscription_id": lic\.stripe_subscription_id,\n', ""),
    ("app/alembic/versions/bbe912687aa5_add_missing_user_phone_metadata_columns.py",
     r"^.*'last_payment_failed_at'.*\n", ""),
    # keep_integration: the usage endpoint reads metered usage
    ("app/routers/keep_integration.py", r"^[ \t]*- routers/metered_billing\.py.*\n", ""),
    ("app/routers/keep_integration.py", r"^[ \t]*GET  /api/billing/usage.*\n", ""),
    ("app/routers/keep_integration.py", r"^# -+\n# 4\. Billing usage.*\n# -+\n", ""),
    ("app/routers/keep_integration.py", r"^# 4\. Billing usage.*\n", ""),
    ("app/routers/keep_integration.py", r"^billing_usage_router = .*\n", ""),
    # main.py: UI pages, descriptions, payment provider metric, Keep usage router
    ("app/main.py", rf'^[ \t]*\("/(?:{_BILLING_PAGES})",\s*"[^"]+"\),\n', ""),
    ("app/main.py", r"^[ \t]*app\.include_router\(_keep\.billing_usage_router.*\n", ""),
    ("app/main.py", r"<rebac\|license\|audit\|billing\|sessions>", "<rebac|license|audit|sessions>"),
    ("app/main.py", r"^[ \t]*- Payments \(Stripe integration\)\n", ""),
    ("app/main.py", r"Bastionary SaaS Backend", "Bastionary Backend"),
    ("app/main.py", r"identity & monetization platform: authentication, SSO/SCIM, licensing, billing, and update delivery",
     "identity platform: authentication, SSO/SCIM, licensing, and update delivery"),
    ("app/main.py", r"identity & monetization platform", "identity platform"),
    ("app/main.py", r"licensing, payments, OIDC", "licensing, OIDC"),
    ("app/main.py", r"^[ \t]*# Licensing & Billing\n", "    # Licensing\n"),
    ("app/main.py", r"^[ \t]*# Payments & Commerce\n", "    # Entitlements\n"),
    ("app/main.py", r"previously-orphan seats \+ security_tools routers?", "previously-orphan security_tools router"),
    ("app/main.py", r"previously-orphan seats \+ security_tools", "previously-orphan security_tools"),
    ("app/main.py", r"(?m)^([ \t]*)try:\n\1    from services\.payments\.router import list_providers as _pp\n"
                    r"\1    pay_n = len\(_pp\(\)\)\n\1except Exception:\n\1    pay_n = 0\n", r"\1pay_n = 0\n"),
    # commands: shared ownership guard keeps working for floating licences
    ("app/commands/definitions.py",
     r"SECURITY: SUBSCRIPTION\.\*/license-scoped commands are registered without a\n"
     r"(\s*)permissions= gate \(self-service\), so the dispatcher's permission loop does NOT\n"
     r"\s*run — without this in-handler ownership check any authenticated user could\n"
     r"\s*pause/resume/cancel/downgrade ANY tenant's subscription \(incl\. live Stripe\)\.",
     "SECURITY: license-scoped commands are registered without a permissions=\n"
     r"\1gate (self-service), so the dispatcher's permission loop does NOT run —\n"
     r"\1without this in-handler ownership check any authenticated user could act\n"
     r"\1on ANY tenant's licence."),
    ("app/commands/definitions.py", r"^[ \t]*# -- New commands: LICENSE multi-machine, floating, subscription cancel,",
     "# -- New commands: LICENSE multi-machine, floating,"),
    # orphaned section comments left by the removed handlers
    ("app/commands/definitions.py",
     r"^[ \t]*#.*(?:\b(?:STRIPE|BILLING|SUBSCRIPTION|DUNNING|AFFILIATE|PAYMENT|CHECKOUT|TRIAL|SEAT)\b"
     r"|Stripe|PayPal|payment commands).*\n", ""),
    ("app/routers/execute.py", r"\(STRIPE\.CHECKOUT,\n# LICENSE\.CREATE, BILLING\.ADD_CREDITS, etc\.\)",
     "(LICENSE.CREATE,\n# etc.)"),
    # misc wording
    ("app/routers/webhooks.py", r"\(same as GitHub/Stripe style\)", "(same as GitHub style)"),
    ("app/services/email_service.py", r"magic\n(\s*)link, billing, MFA, trial-expiring\)", r"magic\n\1link, MFA)"),
    ("app/services/tenant_lifecycle.py", r'"webhooks", "billing"\]', '"webhooks"]'),
    ("app/nav.js", rf"^[ \t]*\{{ href: '/(?:{_BILLING_PAGES})',.*\n", ""),
    ("app/nav.js", r"'Licensing & Billing'", "'Licensing'"),
    ("app/static/nav.js", rf"^[ \t]*\{{ href: '/(?:{_BILLING_PAGES})',.*\n", ""),
    ("app/static/nav.js", r"'Licensing & Billing'", "'Licensing'"),
    ("app/static/architecture.svg", r">Billing Engine<", ">Audit Engine<"),
    ("app/static/architecture.svg", r">Plans · usage · dunning<", ">Hash-chained events<"),
    ("app/static/architecture.svg", r"Users · sessions · audit · billing", "Users · sessions · audit · licenses"),
    ("tests/integration/20-categories-auth-user-team-member-app-install-r.py", r"'STRIPE', ", ""),
)

# ── 4. AST pass ──────────────────────────────────────────────────────────────
# Command categories that are billing (registry.register("CAT.X", ...)).
BILLING_CATEGORIES = ("STRIPE.", "TRIAL.", "BILLING.", "SUBSCRIPTION.", "DUNNING.", "AFFILIATE.",
                      "PAYMENT.", "SEAT.", "CHECKOUT.", "WAITLIST.", "TORQSCAN.", "METERED.",
                      "COUPON.", "INVOICE.", "PRICING.", "PLAN.")
# In these files a module-level def/class/assignment whose name matches is
# billing even when it imports nothing billing (handlers, e-mail senders).
NAME_RE = re.compile(
    r"stripe|billing|subscription|dunning|affiliate|payment|payout|invoice|pricing|"
    r"checkout(?!_?seat)|trial|metered|credit_(?:add|deduct|balance)|seat_(?:usage|check|update)|"
    r"^Seat(?:Usage|Update)Params$|^DownloadGetUrlParams$|^download_get_url$",
    re.IGNORECASE)
NAME_STRIP_FILES = frozenset({"app/commands/definitions.py", "app/services/email_service.py",
                              "app/routers/keep_integration.py", "app/main.py"})
# String elements of module-level literals (dict keys, sets, __all__) to drop.
STR_RE = re.compile(r"^(?:STRIPE|BILLING|SUBSCRIPTION|DUNNING|AFFILIATE|PAYMENT|TRIAL|CHECKOUT|SEAT)\."
                    r"|^(?:trial_expiring|subscription_receipt|checkout_session_id|entitlement_token)$")
# Never removed implicitly; if a rule would, the run fails so a text rule can be added.
PROTECT = frozenset({"lifespan", "_collect_metrics", "_require_license_owner", "_self_or_admin_uid",
                     "register_all_commands", "register_extended_commands", "send_email",
                     "send_template_email", "app", "router", "settings", "get_settings"})


class StripError(RuntimeError):
    pass


def _is_billing_module(module: str | None) -> bool:
    if not module:
        return False
    parts = module.split(".")
    if parts[0] in THIRD_PARTY:
        return True
    if parts[0] in ("routers", "services", "models", "schemas") and len(parts) > 1:
        rest = parts[1:]
        if rest[0] == "schemas" and len(rest) > 1:
            rest = rest[1:]
        name = rest[0].removesuffix("_schemas")
        return name in BILLING_MODULES or name in PACKAGE_ONLY.get(parts[0], ())
    return False


def _billing_alias(package: str | None, name: str) -> bool:
    if package not in ("routers", "services", "models", "schemas", "services.schemas"):
        return False
    return _is_billing_module(f"{package}.{name}")


class _Text:
    """Character-offset helper over source text (ast columns are UTF-8 bytes)."""

    def __init__(self, src: str):
        self.src = src
        self.lines = src.splitlines(keepends=True)
        self.starts = [0]
        for line in self.lines:
            self.starts.append(self.starts[-1] + len(line))

    def off(self, lineno: int, col: int) -> int:
        line = self.lines[lineno - 1]
        return self.starts[lineno - 1] + len(line.encode("utf-8")[:col].decode("utf-8", "ignore"))

    def start(self, node) -> int:
        return self.off(node.lineno, node.col_offset)

    def end(self, node) -> int:
        return self.off(node.end_lineno, node.end_col_offset)

    def stmt_span(self, node) -> tuple[int, int]:
        first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        return self.starts[first - 1], self.starts[node.end_lineno]


def _loaded_names(node) -> set[str]:
    out = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            out.add(n.id)
    return out


def _has_billing_import(node) -> bool:
    for n in ast.walk(node):
        if isinstance(n, ast.Import) and any(_is_billing_module(a.name) for a in n.names):
            return True
        if isinstance(n, ast.ImportFrom):
            if _is_billing_module(n.module):
                return True
            if any(_billing_alias(n.module, a.name) for a in n.names):
                return True
    return False


def _bound(node) -> set[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return {(a.asname or a.name).split(".")[0] for a in node.names}
    out = set()
    targets = []
    if isinstance(node, ast.Assign):
        targets = node.targets
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
        targets = [node.target]
    for t in targets:
        for n in ast.walk(t):
            if isinstance(n, ast.Name):
                out.add(n.id)
    return out


def _register_category(node) -> str | None:
    if (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
            and isinstance(node.value.func, ast.Attribute) and node.value.func.attr == "register"
            and node.value.args and isinstance(node.value.args[0], ast.Constant)
            and isinstance(node.value.args[0].value, str)):
        return node.value.args[0].value
    return None


def _element_spans(text: _Text, elts: list, drop: list[bool]) -> list[tuple[int, int]]:
    """Spans that delete the chosen elements of a comma-separated sequence."""
    spans = []
    src = text.src
    for i, (elt, gone) in enumerate(zip(elts, drop)):
        if not gone:
            continue
        s, e = elt
        m = re.compile(r"[ \t]*,[ \t]*(?:#[^\n]*)?").match(src, e)
        if m:
            spans.append((s, m.end()))
        else:  # last element: take the comma before it
            j = s
            while j > 0 and src[j - 1] in " \t\r\n":
                j -= 1
            if j > 0 and src[j - 1] == "," and i > 0:
                spans.append((j - 1, e))
            else:
                spans.append((s, e))
    return spans


class _Pass:
    def __init__(self, rel: str, src: str, removed: set[str], log: list[str]):
        self.rel = rel
        self.text = _Text(src)
        self.tree = ast.parse(src)
        self.removed = removed
        self.log = log
        self.spans: list[tuple[int, int]] = []
        self.killed: set[int] = set()
        self.by_name = rel in NAME_STRIP_FILES

    def _kill(self, node, why: str):
        names = _bound(node)
        hit = names & PROTECT
        if hit:
            raise StripError(f"{self.rel}:{node.lineno}: would remove protected {sorted(hit)} ({why}); add a text rule")
        self.removed |= names
        self.killed.add(id(node))
        self.spans.append(self.text.stmt_span(node))
        label = ", ".join(sorted(names)) or type(node).__name__
        self.log.append(f"{self.rel}:{node.lineno}: removed {label} ({why})")

    def _live(self, node):
        """Walk ``node`` but skip subtrees already scheduled for removal."""
        stack = [node]
        while stack:
            n = stack.pop()
            if id(n) in self.killed:
                continue
            yield n
            stack.extend(ast.iter_child_nodes(n))

    def _refs_removed(self, node) -> bool:
        for n in self._live(node):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in self.removed:
                return True
        return False

    def _import_from(self, node: ast.ImportFrom):
        if _is_billing_module(node.module):
            self._kill(node, f"imports {node.module}")
            return
        drop = [_billing_alias(node.module, a.name) or ((a.asname or a.name) in self.removed)
                for a in node.names]
        if all(drop):
            self._kill(node, "imports only removed names")
        elif any(drop):
            spans = [(self.text.start(a), self.text.end(a)) for a in node.names]
            self.spans += _element_spans(self.text, spans, drop)
            gone = [(a.asname or a.name) for a, d in zip(node.names, drop) if d]
            self.removed |= set(gone)
            self.log.append(f"{self.rel}:{node.lineno}: dropped import names {gone}")

    def _collection(self, node) -> bool:
        """Drop removed elements of a module-level literal. True if handled."""
        changed = False
        for lit in ast.walk(node):
            if isinstance(lit, (ast.Tuple, ast.List, ast.Set)):
                drop = [(isinstance(e, ast.Name) and e.id in self.removed)
                        or (isinstance(e, ast.Constant) and isinstance(e.value, str)
                            and (e.value in self.removed or STR_RE.search(e.value)))
                        for e in lit.elts]
                if any(drop):
                    spans = [(self.text.start(e), self.text.end(e)) for e in lit.elts]
                    self.spans += _element_spans(self.text, spans, drop)
                    changed = True
            elif isinstance(lit, ast.Dict):
                drop = [isinstance(k, ast.Constant) and isinstance(k.value, str) and bool(STR_RE.search(k.value))
                        for k in lit.keys]
                if any(drop):
                    spans = [(self.text.start(k), self.text.end(v)) for k, v in zip(lit.keys, lit.values)]
                    self.spans += _element_spans(self.text, spans, drop)
                    changed = True
        if changed:
            self.log.append(f"{self.rel}:{node.lineno}: dropped removed elements from a literal")
        return changed

    def _body(self, body: list, top: bool):
        for node in body:
            cat = _register_category(node)
            if cat is not None:
                if cat.startswith(BILLING_CATEGORIES) or (
                        len(node.value.args) > 1 and isinstance(node.value.args[1], ast.Name)
                        and node.value.args[1].id in self.removed):
                    for a in node.value.args[1:3]:
                        if isinstance(a, ast.Name):
                            self.removed.add(a.id)
                    self._kill(node, f"registers {cat}")
                continue
            if isinstance(node, ast.Import):
                if any(_is_billing_module(a.name) for a in node.names):
                    self._kill(node, "imports a removed module")
                continue
            if isinstance(node, ast.ImportFrom):
                self._import_from(node)
                continue
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if not top:
                    self._body(node.body, False)
                    continue
                if node.name in self.removed:
                    self._kill(node, "handler of a removed command")
                elif self.by_name and NAME_RE.search(node.name):
                    self._kill(node, "billing name")
                elif _has_billing_import(node):
                    self._kill(node, "imports a removed module")
                else:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        self._body(node.body, False)
                    if self._refs_removed(node):
                        self._kill(node, "uses a removed name")
                continue
            if not top:
                for attr in ("body", "orelse", "finalbody"):
                    sub = getattr(node, attr, None)
                    if isinstance(sub, list):
                        self._body(sub, False)
                for h in getattr(node, "handlers", []) or []:
                    self._body(h.body, False)
                continue
            # other module-level statements
            if self.by_name and isinstance(node, (ast.Assign, ast.AnnAssign)) and any(
                    NAME_RE.search(n) for n in _bound(node)):
                self._kill(node, "billing name")
            elif _has_billing_import(node):
                self._kill(node, "imports a removed module")
            elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.Expr)) and self._collection(node):
                pass
            elif self._refs_removed(node):
                self._kill(node, "uses a removed name")

    def run(self) -> str | None:
        self._body(self.tree.body, True)
        if not self.spans:
            return None
        src = self.text.src
        out, pos, cuts, size = [], 0, [], 0
        for s, e in sorted(set(self.spans)):
            s = max(s, pos)
            if e <= s:
                continue
            out.append(src[pos:s])
            size += s - pos
            cuts.append(size)
            pos = e
        out.append(src[pos:])
        return _tidy("".join(out), cuts)


def _tidy(text: str, cuts: list[int]) -> str:
    """Drop lines a cut left holding only spaces; cap blank-line runs at two."""
    drop = set()
    for c in cuts:
        ls = text.rfind("\n", 0, c) + 1
        le = text.find("\n", c)
        le = len(text) if le < 0 else le + 1
        line = text[ls:le]
        if line.strip() == "" and line.strip("\r\n") != "":
            drop.add((ls, le))
    for ls, le in sorted(drop, reverse=True):
        text = text[:ls] + text[le:]
    return re.sub(r"\n(?:[ \t]*\n){3,}", "\n\n\n", text)


def strip_python(rel: str, src: str, log: list[str]) -> str:
    removed: set[str] = set()
    for _ in range(25):
        new = _Pass(rel, src, removed, log).run()
        if new is None:
            return src
        try:
            ast.parse(new)
        except SyntaxError as exc:
            raise StripError(f"{rel}: stripping produced invalid Python: {exc}") from exc
        src = new
    raise StripError(f"{rel}: did not converge")


# ── 5. Alembic chain ─────────────────────────────────────────────────────────
_REV_RE = re.compile(r"^revision(?:\s*:[^=]*)?\s*=\s*['\"]([^'\"]+)['\"]", re.MULTILINE)
_DOWN_RE = re.compile(r"^down_revision(?:\s*:[^=]*)?\s*=\s*(.+)$", re.MULTILINE)
CHECK_RE = re.compile(r"stripe|paddle|checkout|billing|subscription|invoice|pricing|affiliate", re.IGNORECASE)
_PAYMENT_MIGRATION_RE = re.compile(r"payment|stripe|paddle|checkout|billing|subscription|invoice|dunning", re.IGNORECASE)


def _revisions(folder: Path) -> dict[str, tuple[Path, list[str], str]]:
    out = {}
    for p in sorted(folder.glob("*.py")):
        text = p.read_text(encoding="utf-8")
        rev = _REV_RE.search(text)
        down = _DOWN_RE.search(text)
        if rev:
            raw = down.group(1).strip() if down else "None"
            out[rev.group(1)] = (p, re.findall(r"['\"]([^'\"]+)['\"]", raw), raw)
    return out


NOOP_TEMPLATE = '''"""No-op placeholder revision {rev}.

The upstream revision only changed tables or columns that the self-hosted
edition does not ship. It is kept as an empty revision so the alembic chain
stays intact (generated by the export strip step).

Revision ID: {rev}
Revises: {down_doc}
"""
from typing import Sequence, Union

revision: str = "{rev}"
down_revision: Union[str, Sequence[str], None] = {down}
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
'''


def repair_alembic(dest: Path, src: Path | None, log: list[str]) -> list[str]:
    folder = dest / "app" / "alembic" / "versions"
    if not folder.is_dir():
        return []
    pools = []
    if src is not None:
        pools = [src / "app" / "alembic" / "versions", src / "alembic" / "versions"]
    pools.append(dest / "alembic" / "versions")  # the root tree of the export itself
    problems = []
    for _ in range(50):
        revs = _revisions(folder)
        missing = sorted({d for _, downs, _ in revs.values() for d in downs} - revs.keys())
        if not missing:
            break
        progressed = False
        for m in missing:
            found = None
            for pool in pools:
                if pool.is_dir():
                    hit = _revisions(pool).get(m)
                    if hit:
                        found = hit
                        break
            if not found:
                problems.append(f"alembic: revision {m} is referenced but not found in any source tree")
                continue
            path, downs, raw = found
            body = path.read_text(encoding="utf-8")
            if _PAYMENT_MIGRATION_RE.search(path.name) or CHECK_RE.search(body):
                out = folder / f"{m}_noop_placeholder.py"
                out.write_text(NOOP_TEMPLATE.format(rev=m, down=raw, down_doc=", ".join(downs) or "None"),
                               encoding="utf-8")
                log.append(f"alembic: wrote no-op {out.name} in place of {path.name}")
            else:
                shutil.copy2(path, folder / path.name)
                log.append(f"alembic: restored {path.name} from {path.parent}")
            progressed = True
        if not progressed:
            break
    revs = _revisions(folder)
    heads = sorted(revs.keys() - {d for _, downs, _ in revs.values() for d in downs})
    log.append(f"alembic: {len(revs)} revisions, heads {heads}")
    return problems


# ── 6. Check ─────────────────────────────────────────────────────────────────
SCAN_ROOTS = ("app", "tests", "tools", "docker-compose.yml", "Dockerfile")
SCAN_SKIP = ("tools/strip_billing.py", "tools/test_strip_billing.py", "tools/export-excludes.txt",
             "tools/export_from_source.py",
             "tools/test_export_from_source.py", "tools/strip_overrides/")
# Same words, other meanings: (path regex, line regex).
ALLOW = (
    (r"app/(routers|services)/webhooks_outbound\.py$", r"subscription"),
    (r"tests/integration/tenant-scoped-webhooks-", r"(?i)subscription"),
    (r"tests/integration/pub-sub-channels-", r"subscription"),
    (r"app/services/graphql_schema\.py$", r"Subscription|subscription"),
    (r"app/(routers|services)/floating_license\.py$", r"(?i)checkout"),
    (r"app/commands/definitions\.py$", r"checkout_seat|CheckoutSeat|CHECKOUT_SEAT"),
)
TEXT_SUFFIXES = {".py", ".js", ".html", ".css", ".svg", ".json", ".txt", ".md", ".yml", ".yaml",
                 ".toml", ".ini", ".cfg", ".sql", ".sh", ".ps1", ".mako", ""}


def scan(dest: Path) -> list[str]:
    hits = []
    for root in SCAN_ROOTS:
        base = dest / root
        files = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file()) if base.is_dir() else []
        for p in files:
            rel = p.relative_to(dest).as_posix()
            if any(rel == s or rel.startswith(s) for s in SCAN_SKIP) or "__pycache__" in rel:
                continue
            if p.suffix.lower() not in TEXT_SUFFIXES:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeError, OSError):
                continue
            for n, line in enumerate(text.splitlines(), 1):
                if not CHECK_RE.search(line):
                    continue
                if any(re.search(pr, rel) and re.search(lr, line) for pr, lr in ALLOW):
                    continue
                hits.append(f"{rel}:{n}: {line.strip()[:160]}")
    return hits


# ── driver ───────────────────────────────────────────────────────────────────
def _remove_targets(dest: Path) -> list[Path]:
    out = []
    for pkg in PACKAGES:
        base = dest / "app" / pkg
        if not base.is_dir():
            continue
        for p in base.iterdir():
            stem = p.name.split(".")[0]
            if p.is_dir() and stem in BILLING_MODULES:
                out.append(p)
            elif p.is_file() and p.suffix == ".py" and stem.removesuffix("_schemas") in BILLING_MODULES:
                out.append(p)
            elif p.is_file() and p.suffix == ".py" and pkg in PACKAGE_ONLY and stem in PACKAGE_ONLY[pkg]:
                out.append(p)
    for rel in EXTRA_REMOVE:
        p = dest / rel
        if p.exists():
            out.append(p)
    return out


def strip(dest: Path, src: Path | None = None) -> tuple[list[str], list[str]]:
    """Apply every cut to the export at ``dest``. Returns (log, problems)."""
    log: list[str] = []
    problems: list[str] = []
    for p in _remove_targets(dest):
        if p.is_dir():
            shutil.rmtree(p)
        else:
            p.unlink()
        log.append(f"deleted {p.relative_to(dest).as_posix()}")
    overrides = dest / "tools" / "strip_overrides"
    if overrides.is_dir():
        for p in sorted(overrides.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                target = dest / p.relative_to(overrides)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, target)
                log.append(f"override {target.relative_to(dest).as_posix()}")
    for rel, pattern, repl in TEXT_RULES:
        p = dest / rel
        if not p.is_file():
            continue
        text = p.read_text(encoding="utf-8")
        new, n = re.subn(pattern, repl, text, flags=re.MULTILINE)
        if n:
            if p.suffix == ".py":  # no blank-line pile-ups inside indented blocks
                new = re.sub(r"\n(?:[ \t]*\n){2,}(?=[ \t]+\S)", "\n\n", new)
            p.write_text(new, encoding="utf-8", newline="")
            log.append(f"text {rel}: {n}x {pattern[:50]!r}")
    for base in (dest / "app", dest / "tests"):
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*.py")):
            if "__pycache__" in p.parts or "alembic" in p.parts:
                continue
            rel = p.relative_to(dest).as_posix()
            src_text = p.read_text(encoding="utf-8")
            try:
                ast.parse(src_text)
            except SyntaxError:
                continue  # generated junk tests that never parsed; scanned below
            new = strip_python(rel, src_text, log)
            if new != src_text:
                p.write_text(new, encoding="utf-8", newline="")
    problems += repair_alembic(dest, src, log)
    log.extend(genericise(dest))
    return log, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--dest", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--src", type=Path, help="canonical checkout (restores missing alembic revisions)")
    parser.add_argument("--check-only", action="store_true", help="only scan; change nothing")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)
    dest = args.dest.resolve()
    problems: list[str] = []
    if not args.check_only:
        try:
            log, problems = strip(dest, args.src.resolve() if args.src else None)
        except StripError as exc:
            print(f"strip failed: {exc}", file=sys.stderr)
            return 2
        for line in log if args.verbose else [line for line in log if not line.startswith("text ")]:
            print(line)
    hits = scan(dest)
    for p in problems:
        print(p, file=sys.stderr)
    if hits:
        print(f"Billing scan: {len(hits)} reference(s) remain:", file=sys.stderr)
        for h in hits:
            print("  " + h, file=sys.stderr)
        return 1
    if problems:
        return 1
    print("Billing scan: clean.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
