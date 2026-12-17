#!/usr/bin/env python3
"""Pre-launch static scan for common vibe-coding security mistakes.

Regex heuristics only: every hit must be reviewed by a human.
  BLOCK  = almost always a real problem -> exit code 1 (No-Go until fixed or justified)
  REVIEW = risky pattern, confirm it is safe (sanitized, intended, dev-only)

Usage:
  python prelaunch_scan.py [repo_root] [--build-dir dist --build-dir .next]
  python prelaunch_scan.py --self-test
Stdlib only. Secret values are masked in output.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# (rule_id, level, catalog_id, regex, hint)
SECRET_RULES = [
    ("secret.llm-key", "BLOCK", "SEC-SUP-007", r"(?<![A-Za-z0-9_-])sk-(?:proj-|ant-|or-)?[A-Za-z0-9_-]{20,}", "OpenAI/Anthropic 類金鑰硬編碼"),
    ("secret.aws", "BLOCK", "SEC-SUP-007", r"AKIA[0-9A-Z]{16}", "AWS Access Key"),
    ("secret.google", "REVIEW", "SEC-SUP-007", r"AIza[0-9A-Za-z_-]{35}", "Google API Key（Firebase Web Key 屬公開設計，但須在 GCP 限制可用 API）"),
    ("secret.github", "BLOCK", "SEC-SUP-007", r"gh[pousr]_[A-Za-z0-9]{36}", "GitHub Token"),
    ("secret.slack", "BLOCK", "SEC-SUP-007", r"xox[baprs]-[A-Za-z0-9-]{10,}", "Slack Token"),
    ("secret.stripe", "BLOCK", "SEC-SUP-007", r"[sr]k_live_[0-9A-Za-z]{20,}", "Stripe live key"),
    ("secret.private-key", "BLOCK", "SEC-SUP-007", r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "私鑰檔內容"),
    ("secret.service-role", "BLOCK", "SEC-SUP-007", r"(?i)service_role[_-]?key[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9._-]{20,}", "Supabase service_role key 值寫進程式（只能放後端 Secret）"),
    ("secret.jwt-literal", "REVIEW", "SEC-SUP-007", r"eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", "硬編碼 JWT（anon key 可接受，其餘不行）"),
    ("secret.generic", "REVIEW", "SEC-SUP-007",
     r"(?i)\b(?:password|passwd|secret|api_?key|access_?token|auth_?token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']", "疑似明文密碼/金鑰賦值"),
]

CODE_RULES = SECRET_RULES + [
    ("env.public-secret", "BLOCK", "SEC-INP-006",
     r"\b(?:NEXT_PUBLIC|VITE|REACT_APP|EXPO_PUBLIC)_(?!FIREBASE_)[A-Z0-9_]*(?:SECRET|PRIVATE|SERVICE_ROLE|PASSWORD|OPENAI|ANTHROPIC|GEMINI|API_KEY)",
     "前端公開環境變數前綴會被打包進 Bundle，機密不可用此前綴"),
    ("inj.sql-fstring", "REVIEW", "SEC-INP-003", r"\b(?:execute|executemany|query|raw|text)\(\s*f[\"']", "SQL 以 f-string 組字串：只放佔位符 ?/常數/已引號的識別字可接受，放輸入值就要改參數化"),
    ("inj.sql-concat", "BLOCK", "SEC-INP-003", r"\b(?:execute|query|raw)\(\s*[\"'`][^\"'`]*[\"'`]\s*(?:\+|%\s)", "SQL 字串串接，改用參數化查詢"),
    ("inj.req-concat", "REVIEW", "SEC-INP-003", r"\$\{\s*req\.(?:body|query|params)|\+\s*req\.(?:body|query|params)", "使用者輸入直接拼接進字串（SQL/指令/路徑）"),
    ("inj.shell", "REVIEW", "SEC-INP-003", r"shell\s*=\s*True|\bos\.(?:system|popen)\(|(?<![.\w])exec(?:Sync)?\(|\beval\(|new Function\(", "指令/程式碼執行，確認不含使用者輸入"),
    ("xss.raw-html", "REVIEW", "SEC-INP-001",
     r"dangerouslySetInnerHTML|\.innerHTML\s*=|\.outerHTML\s*=|insertAdjacentHTML|\bv-html\b|\{@html\b|\|\s*safe\b|mark_safe\(|document\.write\(",
     "原始 HTML 渲染（含 LLM 輸出），需 DOMPurify 等消毒"),
    ("xss.postmessage-star", "REVIEW", "SEC-INP-010", r"postMessage\([^)]*,\s*[\"']\*[\"']", "postMessage 使用 '*'，改為精確 targetOrigin"),
    ("rls.disabled", "BLOCK", "SEC-ACC-002", r"(?i)disable\s+row\s+level\s+security", "關閉 RLS 等於整張表公開"),
    ("rls.true-policy", "REVIEW", "SEC-ACC-002", r"(?i)(?:using|with\s+check)\s*\(\s*true\s*\)", "RLS policy 為 true，僅限真正公開唯讀資料"),
    ("rules.firebase-open", "BLOCK", "SEC-ACC-002", r"allow\s+[\w, ]+:\s*if\s+true\s*;", "Firebase Rules 全開"),
    ("cors.wildcard", "REVIEW", "SEC-ACC-003",
     r"allow_origins\s*=\s*\[\s*[\"']\*|Access-Control-Allow-Origin[\"']?\s*[:,]\s*[\"']\*|\borigin\s*:\s*(?:[\"']\*[\"']|true)\b|\bcors\(\s*\)",
     "CORS 全開，改為來源白名單（帶憑證時絕不可 *）"),
    ("cfg.debug", "BLOCK", "SEC-CFG-008", r"^\s*DEBUG\s*=\s*True\b|\.run\([^)]*debug\s*=\s*True|productionSourceMap\s*:\s*true", "生產環境 Debug / Source Map"),
    ("cfg.default-cred", "BLOCK", "SEC-CFG-008", r"(?i)[\"'](?:admin123|password123|changeme|p@ssw0rd|12345678)[\"']", "預設/弱密碼字面值"),
    ("tls.verify-off", "BLOCK", "SEC-CFG-001", r"\bverify\s*=\s*False|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*[\"']?0", "關閉 TLS 憑證驗證"),
    ("auth.jwt-unverified", "BLOCK", "SEC-AUTH-009",
     r"verify_signature[\"']?\s*:\s*False|algorithms\s*=\s*\[\s*[\"']none|[\"']alg[\"']\s*:\s*[\"']none|\bjwt\.decode\(\s*[^,)]+\)",
     "JWT 未驗簽或允許 alg=none（JS 的 jwt.decode 不驗簽，請用 jwt.verify）"),
    ("auth.weak-secret", "BLOCK", "SEC-AUTH-009",
     r"(?i)\b(?:jwt_?secret|secret_?key|session_?secret)\b\s*[:=]\s*[\"'](?:secret|changeme|dev|test|123456|your[-_\w]*)[\"']", "JWT/Session 密鑰為預設值"),
    ("auth.weak-hash", "REVIEW", "SEC-AUTH-012", r"hashlib\.(?:md5|sha1)\(|createHash\(\s*[\"'](?:md5|sha1)[\"']", "若用於密碼雜湊須改 bcrypt/argon2"),
    ("auth.token-storage", "REVIEW", "SEC-AUTH-004", r"(?i)localStorage\.setItem\(\s*[\"'][^\"']*(?:token|jwt|secret|session|key)", "Token 存 localStorage，XSS 可直接竊取"),
    ("llm.agent-full-access", "REVIEW", "SEC-LLM-012",
     r"(?i)dangerously-skip-permissions|danger-full-access|bypassPermissions|approval_policy\s*=\s*[\"']never|--yolo\b", "AI Agent 預設免確認執行"),
]

SKIP_DIRS = {".git", "node_modules", "vendor", "third_party", ".venv", "venv", "__pycache__", "dist", "build", ".next", "out", "coverage", ".playwright-cli"}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock", "Cargo.lock", "composer.lock"}
SELF_DIR = Path(__file__).resolve().parents[1]  # don't flag this skill's own docs/patterns
ENV_FILE = re.compile(r"(^|[\\/])\.env(\.[^\\/]+)?$")
ENV_OK = re.compile(r"\.(example|sample|template|dist)$")
MAX_BYTES = 2_000_000
MAX_LINE = 1000  # minified/bundled lines: too noisy for code rules (secrets still checked via --build-dir)
DOC_SUFFIXES = {".md", ".txt", ".rst"}  # docs: only secret rules, code patterns in prose are noise


def list_files(root: Path) -> list[Path]:
    try:
        # -c overrides the scanned repo's own config: an untrusted core.fsmonitor would otherwise run a command
        out = subprocess.run(["git", "-c", "core.fsmonitor=false", "ls-files", "-co", "--exclude-standard", "-z"], cwd=root,
                             capture_output=True, check=True).stdout.decode("utf-8", "replace")
        return [root / p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        return walk(root, SKIP_DIRS)


def walk(root: Path, skip: set[str]) -> list[Path]:
    files = []
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in skip]
        files += [Path(d) / n for n in names]
    return files


PLACEHOLDER = re.compile(r"(?i)x{4,}|your|example|placeholder|dummy|replace|changeme|<|\.\.\.|\*{4,}")


SECRET_RES = [re.compile(r[3]) for r in SECRET_RULES]


def mask(rule_id: str, line: str, m: re.Match) -> str:
    if rule_id.startswith("secret."):  # drop everything after the match: multi-part secrets (PEM in JSON) must not leak
        line = line[:m.start()] + m.group(0)[:4] + "...<REDACTED>"
    for rx in SECRET_RES:  # any rule's snippet: a secret elsewhere on the line must not leak
        line = rx.sub("<REDACTED>", line)
    line = line.strip()
    return line[:160] + ("…" if len(line) > 160 else "")


def scan(files: list[Path], rules, root: Path) -> list[tuple]:
    compiled = [(r[0], r[1], r[2], re.compile(r[3], re.M), r[4]) for r in rules]
    secrets_only = [c for c in compiled if c[0].startswith("secret.")]
    hits = []
    for f in files:
        if f.name in SKIP_FILES or ".min." in f.name or SELF_DIR in f.resolve().parents or not f.is_file() or f.stat().st_size > MAX_BYTES:
            continue
        try:
            text = f.read_bytes()
        except OSError:
            continue
        if b"\0" in text[:4096]:
            continue
        active = secrets_only if f.suffix.lower() in DOC_SUFFIXES else compiled
        for n, line in enumerate(text.decode("utf-8", "replace").splitlines(), 1):
            for rid, level, cid, rx, hint in (active if len(line) <= MAX_LINE else secrets_only):
                m = rx.search(line)
                if m and not (rid.startswith("secret.") and PLACEHOLDER.search(m.group(0))):
                    hits.append((level, cid, rid, f"{f.relative_to(root).as_posix()}:{n}", mask(rid, line, m), hint))
    return hits


def run(root: Path, build_dirs: list[str]) -> int:
    root = root.resolve()
    files = list_files(root)
    hits = scan(files, CODE_RULES, root)
    for f in files:
        rel = f.relative_to(root).as_posix()
        if ENV_FILE.search(rel) and not ENV_OK.search(rel):
            hits.append(("BLOCK", "SEC-SUP-007", "git.env-tracked", rel, "", ".env 檔未被 .gitignore 排除（已進版本庫或將被加入）"))
    for b in build_dirs:
        bdir = (root / b)
        if not bdir.is_dir():
            print(f"[WARN] build dir 不存在：{b}（請先 build）")
            continue
        bfiles = walk(bdir, set())
        hits += scan(bfiles, SECRET_RULES, root)
        hits += [("REVIEW", "SEC-CFG-005", "build.sourcemap", f.relative_to(root).as_posix(), "", "正式部署不應公開 .map")
                 for f in bfiles if f.suffix == ".map"]

    order = {"BLOCK": 0, "REVIEW": 1}
    hits.sort(key=lambda h: (order[h[0]], h[1], h[3]))
    for level, cid, rid, loc, snippet, hint in hits:
        print(f"[{level}] {cid} {rid} {loc}\n    {hint}" + (f"\n    > {snippet}" if snippet else ""))
    blocks = sum(h[0] == "BLOCK" for h in hits)
    print(f"\n掃描 {len(files)} 個檔案：BLOCK {blocks}、REVIEW {len(hits) - blocks}。"
          + ("有 BLOCK → No-Go，修正或在報告中逐條說明誤判理由。" if blocks else "無 BLOCK；這只是 regex 快篩，不代表沒有漏洞，REVIEW 仍須逐條人工確認。"))
    return 1 if blocks else 0


def self_test() -> int:
    samples = {
        "a.py": 'KEY = "sk-abcdefghijklmnopqrstuvwxyz123456"\ncur.execute(f"SELECT * FROM u WHERE id={uid}")\n'
                'subprocess.run(cmd, shell=True)\nDEBUG = True\nrequests.get(u, verify=False)\n',
        "b.js": 'const k = import.meta.env.VITE_OPENAI_API_KEY;\nel.innerHTML = reply;\n'
                'localStorage.setItem("access_token", t);\nconst p = jwt.decode(token);\nre.exec(s);\n',
        "c.sql": "create policy x on t for select using (true);\nalter table t disable row level security;\n",
        "clean.py": 'cur.execute("SELECT * FROM u WHERE id = %s", (uid,))\nKEY = os.environ["OPENAI_API_KEY"]\n'
                    'model = YOLO("best.pt")\nTOKEN = "ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"\n',
        "grant.sql": "grant select on public.t to service_role;\n",
        "dev.json": '{"privateKeyPem": "-----BEGIN PRIVATE KEY-----\\nMC4CAQAwBQYDK2VwTOPSECRETBODY\\n-----END PRIVATE KEY-----"}\n',
        "d.py": 'cur.execute(f"SELECT {x}", key="sk-ZZZZZZZZZZZZZZZZZZZZZZZZ")\n',
        ".env": "X=1\n",
        ".env.example": "X=\n",
    }
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for name, body in samples.items():
            (root / name).write_text(body, encoding="utf-8")
        hits = scan(walk(root, SKIP_DIRS), CODE_RULES, root)
        got = {(h[2], h[3].split(":")[0]) for h in hits}
        for want in [("secret.llm-key", "a.py"), ("inj.sql-fstring", "a.py"), ("inj.shell", "a.py"), ("cfg.debug", "a.py"),
                     ("tls.verify-off", "a.py"), ("env.public-secret", "b.js"), ("xss.raw-html", "b.js"),
                     ("auth.token-storage", "b.js"), ("auth.jwt-unverified", "b.js"), ("rls.true-policy", "c.sql"),
                     ("rls.disabled", "c.sql")]:
            assert want in got, f"missed {want}"
        assert not any(f in ("clean.py", "grant.sql") for _, f in got), f"false positive: {got}"
        assert ("secret.private-key", "dev.json") in got and all("TOPSECRETBODY" not in h[4] for h in hits), "PEM body leaked"
        assert not any(h[2] == "inj.shell" and h[3].startswith("b.js") for h in hits), "re.exec( must not match"
        assert all("abcdefghij" not in h[4] for h in hits), "secret not masked"
        assert all("ZZZZZZZZ" not in h[4] for h in hits), "secret leaked via non-secret rule snippet"
        print("self-test OK")
        return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--build-dir", action="append", default=[], help="建置輸出資料夾（如 dist、.next），可重複")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    sys.exit(self_test() if a.self_test else run(Path(a.root), a.build_dir))
