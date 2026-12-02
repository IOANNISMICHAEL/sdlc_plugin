#!/usr/bin/env python3
"""Language-agnostic secret scanner for working-tree changes.

Layers (any hit is a finding):
  1. Known credential formats (cloud, VCS, payment, AI, chat, package registries, JWT, private keys).
  2. Credentials embedded in URLs (scheme://user:password@host).
  3. Secret-named keys assigned a literal value, in any syntax (code, JSON, YAML, TOML, .env, INI, shell, Dockerfile).
  4. High-entropy literals that look like keys even without a telling name.
  5. Sensitive files being added (.env, private keys, keystores, cloud credentials, Terraform state).

Suppress a reviewed false positive with `pragma: allowlist secret` (or `gitleaks:allow`) on the line,
or list path globs in a `.secretscanignore` file at the repo root.

Usage:
  secret_scan.py [--repo DIR] [--mode changed|branch|all] [--json]
    changed  uncommitted changes: added lines in tracked files + full content of new untracked files (default)
    branch   everything on this branch since it left the default branch, plus uncommitted changes
    all      every tracked and untracked (not ignored) file
Exit code: 0 clean, 1 findings, 2 scan error.
Findings never print the secret itself, only a masked hint.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import math
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

MAX_FILE_BYTES = 2_000_000
MAX_TOTAL_BYTES = 30_000_000
ALLOW_MARKERS = ("pragma: allowlist secret", "gitleaks:allow", "secret-scan: allow")

# ---------------------------------------------------------------- layer 1: known formats
KNOWN = [
    ("private key", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----"),
    ("AWS access key id", r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b"),
    ("GitHub token", r"\bgh[pousr]_[A-Za-z0-9]{36,255}\b"),
    ("GitHub fine-grained token", r"\bgithub_pat_[A-Za-z0-9_]{60,255}\b"),
    ("GitLab token", r"\bgl(?:pat|dt|ptt|rt|soat|cbt|imt)-[A-Za-z0-9_\-]{20,}\b"),
    ("Anthropic key", r"\bsk-ant-(?:api|admin)\d{2}-[A-Za-z0-9_\-]{40,}"),
    ("OpenAI key", r"\bsk-(?:proj|svcacct|admin)-[A-Za-z0-9_\-]{40,}|\bsk-[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20}\b"),
    ("Google API key", r"\bAIza[0-9A-Za-z_\-]{35}\b"),
    ("Google OAuth client secret", r"\bGOCSPX-[A-Za-z0-9_\-]{28}\b"),
    ("Slack token", r"\bxox[abposr]-[A-Za-z0-9\-]{10,}"),
    ("Slack webhook", r"https://hooks\.slack\.com/(?:services|workflows|triggers)/[A-Za-z0-9/_\-]{20,}"),
    ("Discord webhook", r"https://(?:ptb\.|canary\.)?discord(?:app)?\.com/api/webhooks/\d+/[A-Za-z0-9_\-]{30,}"),
    ("Stripe secret key", r"\b(?:sk|rk)_live_[A-Za-z0-9]{20,}\b"),
    ("Stripe webhook secret", r"\bwhsec_[A-Za-z0-9]{24,}\b"),
    ("Twilio API key", r"\bSK[0-9a-f]{32}\b"),
    ("SendGrid key", r"\bSG\.[A-Za-z0-9_\-]{22}\.[A-Za-z0-9_\-]{43}\b"),
    ("Mailgun key", r"\bkey-[0-9a-f]{32}\b"),
    ("Hugging Face token", r"\bhf_[A-Za-z0-9]{34,}\b"),
    ("npm token", r"\bnpm_[A-Za-z0-9]{36}\b"),
    ("PyPI token", r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_\-]{50,}"),
    ("Shopify token", r"\bshp(?:at|ca|pa|ss)_[a-fA-F0-9]{32}\b"),
    ("DigitalOcean token", r"\bdo[pro]_v1_[a-f0-9]{64}\b"),
    ("Databricks token", r"\bdapi[a-f0-9]{32}(?:-\d)?\b"),
    ("Doppler token", r"\bdp\.(?:pt|st|sa|ct|scim|audit)\.[A-Za-z0-9]{40,}\b"),
    ("Atlassian token", r"\bATATT3[A-Za-z0-9_\-=]{50,}"),
    ("Linear key", r"\blin_api_[A-Za-z0-9]{40}\b"),
    ("Notion token", r"\b(?:secret_[A-Za-z0-9]{43}|ntn_[A-Za-z0-9]{40,})\b"),
    ("Supabase token", r"\bsbp_[a-f0-9]{40}\b"),
    ("Postman key", r"\bPMAK-[a-f0-9]{24}-[a-f0-9]{34}\b"),
    ("Telegram bot token", r"\b\d{8,10}:AA[A-Za-z0-9_\-]{33}\b"),
    ("Azure storage key", r"AccountKey=[A-Za-z0-9+/]{80,}={0,2}"),
    ("Azure SAS signature", r"[?&]sig=[A-Za-z0-9%+/]{40,}={0,2}"),
    ("Context7 key", r"\bctx7sk-[A-Za-z0-9\-]{20,}"),
    ("Square token", r"\bsq0(?:atp|csp)-[A-Za-z0-9_\-]{22,}\b"),
    ("JSON Web Token", r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
]
KNOWN_RE = [(label, re.compile(rx)) for label, rx in KNOWN]

# ---------------------------------------------------------------- layer 2: URL credentials
URL_CRED_RE = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.\-]{1,20}://([^/\s:@'\"`]{1,128}):([^@\s/'\"`]{3,256})@([^\s/:'\"`]+)")
LOCAL_HOST_RE = re.compile(r"^(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[?::1\]?|host\.docker\.internal|[\w\-]+\.local)$", re.I)
# ADO.NET / JDBC / ODBC style: "Server=db;User Id=sa;Password=...;"
CONN_STRING_RE = re.compile(r"(?:^|[;\s\"'])(?:password|pwd)\s*=\s*([^;'\"\s]{4,128})", re.I)
CONN_CONTEXT_RE = re.compile(r"(?:server|host|data source|address|user id|uid|database|initial catalog)\s*=", re.I)

# ---------------------------------------------------------------- layer 3: secret-named assignments
SECRET_WORDS = (
    r"pass(?:word|wd|phrase)?|pwd|secret|token|api[_\-.]?key|apikey|access[_\-.]?key|private[_\-.]?key"
    r"|client[_\-.]?secret|auth[_\-.]?(?:key|token)|credentials?|signing[_\-.]?key|encryption[_\-.]?key"
    r"|session[_\-.]?key|master[_\-.]?key|bearer|dsn|conn(?:ection)?[_\-.]?str(?:ing)?|webhook[_\-.]?url"
)
ASSIGN_RE = re.compile(
    r"(?P<key>[A-Za-z0-9_.\-]*(?:" + SECRET_WORDS + r")[A-Za-z0-9_.\-]*)"
    r"[\"'`]?\]?(?:\s*:\s*[&A-Za-z_][\w<>\[\]&.,?| ]{0,40}?(?=\s*=[^=>]))?\s*(?P<op>:=|=>|===|==|=|:)\s*"
    r"(?:(?P<q>[\"'`])(?P<qval>(?:(?!(?P=q)).){1,512})(?P=q)|(?P<bval>[^\s,;#'\"`)\]}]{1,512}))",
    re.IGNORECASE,
)
SECRET_AT_BOUNDARY_RE = re.compile(r"(?:^|[^A-Za-z]|(?<=[a-z])(?=[A-Z]))(?i:" + SECRET_WORDS + r")")
# Keys that contain a secret word but name something that is not a secret value.
NON_SECRET_KEY_RE = re.compile(
    r"(?:_|-|\.|^)(?:name|names|id|ids|type|types|url|uri|endpoint|path|file|filename|dir|env|var|field|fields"
    r"|length|len|count|ttl|expiry|expires|expiration|header|prefix|suffix|regex|pattern|hint|label|policy|min"
    r"|max|hash|hashed|reset|required|enabled|policy|format|placeholder|limit|limits|usage|estimate|budget"
    r"|validator|validation|strength|confirm|confirmation|field|input|error|errors|message|ref|arn|version"
    r"|location|source|provider|store|manager|service|mode|style|class|scope|scopes|audience|issuer|kind)$"
    r"|^(?:max|min|num|total|input|output|prompt|completion|context)[_\-]?tokens?$|tokeniz",
    re.IGNORECASE,
)
CONFIG_SUFFIXES = {".env", ".ini", ".cfg", ".conf", ".properties", ".yaml", ".yml", ".toml", ".sh", ".bash",
                   ".zsh", ".envrc", ".tfvars", ".hcl"}
CONFIG_NAMES = {"dockerfile", "containerfile", ".npmrc", ".pypirc", ".netrc", "docker-compose.yml"}
PLACEHOLDER_RE = re.compile(
    r"change[_\-]?me|example|placeholder|your[_\-]|<[^>]*>|x{4,}|\*{3,}|redacted|dummy|fake|sample|replace[_\-]?me"
    r"|^(?:secret|password|passwd|token|test|testing|none|null|nil|undefined|true|false|todo|tbd|n/?a|empty|default"
    r"|admin|root|user|guest|demo|foo|bar|baz|qwerty|abc123|123456|12345678|password123|\.{2,})$",
    re.IGNORECASE,
)
REFERENCE_RE = re.compile(
    r"^\$|\$\{|^\{[^{}]*\}$|^\{\{|\}\}$|^%\(|^%[A-Z_]+%$|^#\{|^env[:(]|^vault:|^arn:|^ENC\[|^sops:|^secret[:/]|^ssm:|^op://"
    r"|^projects/[^/]+/secrets/|process\.env|os\.environ|getenv|System\.getenv|ENV\[|config\.|settings\."
    r"|^[A-Z][A-Z0-9_]{2,}$|^\w+\(.*\)$|^@|^/run/secrets/",
)

# ---------------------------------------------------------------- layer 4: high-entropy literals
HIGH_ENTROPY_RE = re.compile(r"(?<![A-Za-z0-9+/=_\-])([A-Za-z0-9+/_\-]{32,256}={0,2})(?![A-Za-z0-9+/=_\-])")
ENTROPY_CONTEXT_SKIP = re.compile(
    r"integrity|sha\d*|hash|checksum|digest|etag|nonce|fingerprint|data:[a-z]+/|base64,|uuid|guid|commit|revision"
    r"|\bexamples?[\"']?\s*[:=]|-----BEGIN CERTIFICATE|ssh-(?:rsa|ed25519)|ecdsa-sha2|\bsrc=|\bhref=|import |from |require\(",
    re.IGNORECASE,
)
SKIP_ENTROPY_FILES = re.compile(
    r"(?:^|/)(?:package-lock\.json|pnpm-lock\.yaml|yarn\.lock|bun\.lockb?|poetry\.lock|uv\.lock|Cargo\.lock|go\.sum"
    r"|Gemfile\.lock|composer\.lock|Pipfile\.lock|flake\.lock|.*\.(?:lock|svg|map|snap|ipynb|min\.js|min\.css|pem\.pub|pub))$",
    re.IGNORECASE,
)

# ---------------------------------------------------------------- layer 5: sensitive files
SENSITIVE_FILES = [
    ("environment file", re.compile(r"(?:^|/)\.env(?:\.(?!example$|sample$|template$|dist$|defaults?$)[\w.\-]+)?$", re.I)),
    ("private key file", re.compile(r"(?:^|/)(?:id_(?:rsa|dsa|ecdsa|ed25519)|.*\.(?:pem|key|p12|pfx|jks|keystore|ppk|asc|gpg))$", re.I)),
    ("cloud credentials file", re.compile(r"(?:^|/)(?:credentials(?:\.json)?|service[-_]?account.*\.json|gcp[-_].*key.*\.json|\.netrc|\.pgpass|kubeconfig|.*\.kubeconfig)$", re.I)),
    ("Terraform state", re.compile(r"(?:^|/).*\.tfstate(?:\.backup)?$", re.I)),
]
NOT_SENSITIVE = re.compile(r"\.(?:pub|crt|cer|csr)$|(?:^|/)(?:test|tests|fixtures?|__fixtures__|testdata|examples?)/", re.I)


@dataclass
class Finding:
    path: str
    line: int
    rule: str
    hint: str

    def text(self) -> str:
        where = f"{self.path}:{self.line}" if self.line else self.path
        return f"{where} {self.rule} ({self.hint})"


def entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = {c: s.count(c) for c in set(s)}
    return -sum(n / len(s) * math.log2(n / len(s)) for n in counts.values())


def mask(s: str) -> str:
    s = s.strip()
    return (s[:4] + "****") if len(s) > 8 else "****"


def is_config_file(path: str) -> bool:
    p = Path(path)
    name = p.name.lower()
    return p.suffix.lower() in CONFIG_SUFFIXES or name in CONFIG_NAMES or name.startswith(".env") or name.endswith(".env")


def low_variety(v: str) -> bool:
    return len(set(v)) <= max(3, len(v) // 8)


def assignment_hit(m: re.Match, config: bool) -> str | None:
    key, op = m.group("key"), m.group("op")
    value = m.group("qval") if m.group("qval") is not None else m.group("bval")
    if value is None or NON_SECRET_KEY_RE.search(key) or not SECRET_AT_BOUNDARY_RE.search(key):
        return None
    if len(re.split(r"[_\-.]|(?<=[a-z])(?=[A-Z])", key)) > 6 or re.search(r"_\d{3,}$", key):
        return None  # a sentence-like identifier (message keys, error codes), not a credential name
    if m.group("q") is None and not config:
        return None  # unquoted value in code is an expression or identifier, not a literal
    if op == ":" and m.group("q") is None and not config:
        return None
    v = value.strip()
    if v.count(" ") >= 2 or (not config and " " in v):
        return None  # prose (messages, descriptions), not a credential
    core = v.strip("[]<>|(){}_")
    if re.fullmatch(r"[A-Za-z]+(?:[_\-. ][A-Za-z]+)*", core) and len(core) < 40:
        return None
    if re.match(r"^[a-z][a-z0-9+.\-]*://[^:@/\s]*@?[^:@\s]*$", v, re.I) or re.match(r"^(?:/|\./|\.\./|~/)\S+$", v) \
            or re.search(r"\.(?:json|pem|key|p12|pfx|txt|ya?ml|toml|ini|cfg|crt)$", v, re.I):
        return None  # a URL without credentials, or a path to a file
    if REFERENCE_RE.search(core):
        return None  # a bracketed special token or name like "[BEGIN_AUDIO]"
    if len(v) < 8 or v.isdigit() or low_variety(v) or PLACEHOLDER_RE.search(v) or REFERENCE_RE.search(v):
        return None
    if re.fullmatch(r"[A-Za-z]+(?:[_\-. /][A-Za-z]+)*", v) and (not config or len(v) < 20):
        return None  # words only: a label, header name or slug ("X-Api-Token", "password-reset")
    passwordish = re.search(r"pass|pwd", key, re.I) is not None
    if passwordish:
        return None if entropy(v) < 2.5 else v
    return v if len(v) >= 12 and entropy(v) >= 3.0 else None


CODE_SUFFIXES = {".py", ".pyi", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".java", ".kt", ".kts", ".scala",
                 ".c", ".h", ".cc", ".cpp", ".hpp", ".cs", ".rs", ".rb", ".php", ".swift", ".m", ".mm", ".dart",
                 ".lua", ".ex", ".exs", ".erl", ".clj", ".vue", ".svelte", ".sql", ".r", ".jl"}
ID_PREFIX_RE = re.compile(r"^(?:chatcmpl|msg|req|run|thread|asst|file|cus|pi|ch|evt|sub|in|txn|prod|price|toolu|call"
                          r"|resp|batch|org|proj|user|sess|conv|job|ft|ftjob|step|vs|batch|ws|wh|acct|tok_test)[-_]")


def decodes_to_text(tok: str) -> bool:
    import base64
    try:
        raw = base64.b64decode(tok + "=" * (-len(tok) % 4), altchars=b"-_" if ("-" in tok or "_" in tok) else None)
    except Exception:
        return False
    return len(raw) >= 16 and sum(32 <= b < 127 for b in raw) / len(raw) > 0.95


SEQUENCES = ("abcdefgh", "ABCDEFGH", "01234567", "qwertyui", "QWERTYUI")


def looks_structured(tok: str) -> bool:
    """True for alphabet constants, base64 binary blobs and word-built identifiers, which are not keys."""
    if ID_PREFIX_RE.match(tok) or decodes_to_text(tok):
        return True
    if any(seq in tok for seq in SEQUENCES) or tok.startswith("AAAA"):
        return True
    if re.search(r"[A-Z]{10,}|[a-z]{10,}", tok):
        return True  # a long single-case letter run means words, not random data
    words = re.findall(r"[A-Z]?[a-z]{3,}|[A-Z]{3,}(?![a-z])", tok)
    if words and sum(map(len, words)) >= 0.6 * len(tok) and sum(map(len, words)) / len(words) >= 4.0:
        return True  # CamelCase or snake_case identifier built from words (tuned: misreads about 1% of random keys)
    words = [w for w in re.split(r"[_\-]", tok) if w]
    return len(words) >= 3 and sum(bool(re.fullmatch(r"[A-Za-z]{3,}", w)) for w in words) >= 3


def scan_line(line: str, path: str, config: bool, entropy_ok: bool, code: bool = False) -> list[tuple[str, str]]:
    if any(marker in line for marker in ALLOW_MARKERS):
        return []
    hits: list[tuple[str, str]] = []
    covered: list[tuple[int, int]] = []
    for label, rx in KNOWN_RE:
        for m in rx.finditer(line):
            token = m.group(0)
            body = token.split("_", 1)[-1] if "_" in token[:12] else token
            if label != "private key" and (low_variety(body) or PLACEHOLDER_RE.search(body)):
                continue
            hits.append((label, mask(token)))
            covered.append(m.span())
    for m in URL_CRED_RE.finditer(line):
        user, pw, host = m.group(1), m.group(2), m.group(3)
        if LOCAL_HOST_RE.match(host) or pw == user:
            continue  # local development credentials
        if not (PLACEHOLDER_RE.search(pw) or REFERENCE_RE.search(pw) or REFERENCE_RE.search(user) or low_variety(pw)):
            hits.append(("credentials in URL", f"{m.group(1)}:****@"))
            covered.append(m.span())
    if CONN_CONTEXT_RE.search(line):
        for m in CONN_STRING_RE.finditer(line):
            pw = m.group(1)
            if not (PLACEHOLDER_RE.search(pw) or REFERENCE_RE.search(pw) or low_variety(pw)):
                hits.append(("password in connection string", mask(pw)))
                covered.append(m.span())
    for m in (ASSIGN_RE.finditer(line) if len(line) <= 1000 else ()):
        if any(a <= m.start() < b for a, b in covered):
            continue
        v = assignment_hit(m, config)
        if v:
            hits.append((f"hardcoded value for '{m.group('key')}'", mask(v)))
            covered.append(m.span())
    if entropy_ok and len(line) <= 1000 and not ENTROPY_CONTEXT_SKIP.search(line):
        for m in HIGH_ENTROPY_RE.finditer(line):
            tok = m.group(1)
            if any(a <= m.start() < b for a, b in covered) or "/" in tok or tok.startswith(("-", "_")):
                continue
            if code and not re.search(r"[\"'`]$", line[:m.start()]):
                continue  # in source code, an unquoted token is an identifier or expression
            if looks_structured(tok):
                continue
            classes = sum(bool(re.search(c, tok)) for c in (r"[a-z]", r"[A-Z]", r"\d"))
            if classes == 3 and entropy(tok) >= 4.3 and not re.fullmatch(r"[0-9a-fA-F\-]+", tok):
                hits.append(("high-entropy string, possible key", mask(tok)))
    return hits


def scan_text(path: str, text: str, only_lines: set[int] | None = None) -> list[Finding]:
    config = is_config_file(path)
    code = Path(path).suffix.lower() in CODE_SUFFIXES
    entropy_ok = not SKIP_ENTROPY_FILES.search(path)
    findings = []
    in_pem = False
    for i, line in enumerate(text.splitlines(), 1):
        # Base64 bodies of PEM blocks (certificates, public keys) are not secrets by themselves.
        # A private key block is reported once, on its BEGIN line, by the known-format layer.
        if "-----BEGIN " in line:
            in_pem = True
        elif "-----END " in line:
            in_pem = False
            continue
        elif in_pem:
            continue
        if only_lines is not None and i not in only_lines:
            continue
        if len(line) > 5000:
            line = line[:5000]
        for rule, hint in scan_line(line, path, config, entropy_ok, code):
            findings.append(Finding(path, i, rule, hint))
    # Many unlabeled high-entropy strings in one file means a data blob (fixtures, vocabularies, fonts):
    # report it once so a real key elsewhere is not buried.
    blobs = [f for f in findings if f.rule.startswith("high-entropy")]
    if len(blobs) > 5:
        findings = [f for f in findings if not f.rule.startswith("high-entropy")]
        findings.append(Finding(path, blobs[0].line, f"{len(blobs)} high-entropy strings (data file or embedded keys)",
                                "review it, then list it in .secretscanignore if it is data"))
    return findings


def sensitive_file(path: str) -> str | None:
    if NOT_SENSITIVE.search(path):
        return None
    for label, rx in SENSITIVE_FILES:
        if rx.search(path):
            return label
    return None


# ---------------------------------------------------------------- git plumbing
def git(repo: Path, *args: str, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=str(repo),
                          capture_output=True, text=True, timeout=20, check=check,
                          encoding="utf-8", errors="replace")


def has_head(repo: Path) -> bool:
    return git(repo, "rev-parse", "--verify", "--quiet", "HEAD").returncode == 0


def default_base(repo: Path) -> str | None:
    for ref in ("origin/HEAD", "origin/main", "origin/master", "main", "master"):
        if git(repo, "rev-parse", "--verify", "--quiet", ref).returncode == 0:
            mb = git(repo, "merge-base", "HEAD", ref)
            if mb.returncode == 0 and mb.stdout.strip():
                return mb.stdout.strip()
    return None


def untracked(repo: Path) -> list[str]:
    res = git(repo, "ls-files", "-z", "--others", "--exclude-standard")
    return [p for p in res.stdout.split("\0") if p] if res.returncode == 0 else []


def added_lines(repo: Path, base: str | None) -> dict[str, set[int]]:
    """Map each changed tracked file to the line numbers added relative to base (or the index if no commits)."""
    args = ["diff", "--no-color", "--no-ext-diff", "-U0", "--no-renames"]
    args += [base] if base else ["--cached"]
    res = git(repo, *args)
    out: dict[str, set[int]] = {}
    current = None
    for line in res.stdout.splitlines():
        if line.startswith("+++ "):
            target = line[4:]
            if target.startswith('"') and target.endswith('"'):
                target = target[1:-1].encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8", "replace")
            current = None if target == "/dev/null" else target[2:] if target.startswith("b/") else target
            if current is not None:
                out.setdefault(current, set())
        elif line.startswith("@@") and current is not None:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            if m:
                start, count = int(m.group(1)), int(m.group(2) or 1)
                out[current].update(range(start, start + count))
    return out


def load_ignore(repo: Path) -> list[str]:
    f = repo / ".secretscanignore"
    if not f.is_file():
        return []
    return [ln.strip() for ln in f.read_text(errors="ignore").splitlines() if ln.strip() and not ln.startswith("#")]


def ignored(path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(path, g) or fnmatch.fnmatch(Path(path).name, g) for g in globs)


def file_digest(path: Path) -> str | None:
    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()
    except OSError:
        return None


def collect_targets(repo: Path, mode: str) -> dict[str, set[int] | None]:
    """Return {relative path: added line numbers, or None to scan the whole file}."""
    targets: dict[str, set[int] | None] = {}
    if mode == "staged":  # exactly what the next commit contains (pre-commit hook)
        return added_lines(repo, None)
    if mode == "all":
        res = git(repo, "ls-files", "-z")
        for p in res.stdout.split("\0"):
            if p:
                targets[p] = None
    else:
        base = None
        if has_head(repo):
            base = (default_base(repo) or "HEAD") if mode == "branch" else "HEAD"
        targets.update(added_lines(repo, base))
        if not has_head(repo):
            # no commits yet: staged files are new files, scan whole content of unstaged changes too
            unstaged = git(repo, "diff", "--name-only", "-z")
            for p in unstaged.stdout.split("\0"):
                if p:
                    targets[p] = None
    for p in untracked(repo):
        targets[p] = None
    return targets


def is_binary(data: bytes) -> bool:
    return b"\0" in data[:8000]


def scan_repo(repo: Path, mode: str = "changed", skip_unchanged: dict[str, str] | None = None) -> tuple[list[Finding], list[str]]:
    """Scan and return (findings, notes). skip_unchanged maps path -> digest recorded earlier; equal digests are skipped."""
    globs = load_ignore(repo)
    findings: list[Finding] = []
    notes: list[str] = []
    budget = MAX_TOTAL_BYTES
    added = set()
    if mode == "staged":
        res = git(repo, "diff", "--cached", "--name-only", "-z", "--diff-filter=A")
        added = {p for p in res.stdout.split("\0") if p}
    for rel, lines in sorted(collect_targets(repo, mode).items()):
        if ignored(rel, globs):
            continue
        full = repo / rel
        if mode == "staged":
            blob = subprocess.run(["git", "show", f":{rel}"], cwd=str(repo), capture_output=True, timeout=20)
            if blob.returncode != 0:
                continue
            data = blob.stdout
        else:
            if not full.is_file():
                continue
            if skip_unchanged is not None and skip_unchanged.get(rel) == file_digest(full):
                continue
            data = None
        label = sensitive_file(rel) if (lines is None or rel in added) else None
        if label:
            findings.append(Finding(rel, 0, f"{label} would be committed", "add it to .gitignore"))
        size = len(data) if data is not None else full.stat().st_size
        if size > MAX_FILE_BYTES or size > budget:
            notes.append(f"not scanned (too large): {rel}")
            continue
        if data is None:
            data = full.read_bytes()
        if is_binary(data):
            continue
        budget -= size
        findings.extend(scan_text(rel, data.decode("utf-8", "replace"), lines))
    return findings, notes


def main() -> int:
    ap = argparse.ArgumentParser(description="Scan working-tree changes for secrets.")
    ap.add_argument("--repo", default=".")
    ap.add_argument("--mode", choices=("changed", "staged", "branch", "all"), default="changed",
                    help="changed: uncommitted work; staged: the next commit (pre-commit); branch: since the default branch; all: every tracked file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo).resolve()
    if git(repo, "rev-parse", "--is-inside-work-tree").returncode != 0:
        print("not a git repository", file=sys.stderr)
        return 2
    try:
        top = Path(git(repo, "rev-parse", "--show-toplevel").stdout.strip())
        findings, notes = scan_repo(top, args.mode)
    except Exception as exc:  # report, never crash silently
        print(f"scan error: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({"findings": [f.__dict__ for f in findings], "notes": notes}, indent=2))
    else:
        for f in findings:
            print(f.text())
        for n in notes:
            print(n)
        print(f"{len(findings)} finding(s)" if findings else "clean")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
