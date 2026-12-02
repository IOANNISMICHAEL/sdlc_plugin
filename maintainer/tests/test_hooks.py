"""Tests for the plugin hooks. Run: python3 -m unittest discover -s tests"""
from __future__ import annotations
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOKS = REPO / ".claude" / "hooks" / "engineering-workflow"
SCANNER = REPO / ".agents" / "skills" / "engineering-standards" / "scripts" / "secret_scan.py"
sys.path.insert(0, str(SCANNER.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import secret_scan  # noqa: E402
from secret_corpus import NEGATIVES, POSITIVES, rnd  # noqa: E402

# Built at runtime so this file never contains a literal secret.
FAKE_GH_TOKEN = "ghp_" + rnd(36)


def run_hook(name: str, payload: dict) -> dict:
    res = subprocess.run([sys.executable, str(HOOKS / name)], input=json.dumps(payload),
                         capture_output=True, text=True, timeout=15)
    assert res.returncode == 0, res.stderr
    return json.loads(res.stdout) if res.stdout.strip() else {}


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True)


def new_repo(commit: bool = True) -> Path:
    root = Path(tempfile.mkdtemp())
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    if commit:
        (root / "README.md").write_text("hi\n")
        git(root, "add", ".")
        git(root, "commit", "-qm", "init")
    return root


class ReadGuard(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())

    def decision(self, rel: str, **extra) -> str | None:
        out = run_hook("read_guard.py", {"cwd": str(self.root), "tool_input": {"file_path": str(self.root / rel), **extra}})
        return out.get("hookSpecificOutput", {}).get("permissionDecision")

    def test_blocks_large_lockfile_full_read(self):
        (self.root / "package-lock.json").write_text("x" * 40_000)
        self.assertEqual(self.decision("package-lock.json"), "deny")

    def test_allows_small_lockfile(self):
        (self.root / "package-lock.json").write_text("{}")
        self.assertIsNone(self.decision("package-lock.json"))

    def test_allows_tight_slice(self):
        (self.root / "graph.json").write_text("{}")
        self.assertIsNone(self.decision("graph.json", offset=1, limit=100))

    def test_blocks_graph_and_bundles(self):
        (self.root / "graph.json").write_text("{}")
        (self.root / "app.min.js").write_text("x")
        self.assertEqual(self.decision("graph.json"), "deny")
        self.assertEqual(self.decision("app.min.js"), "deny")

    def test_allows_normal_and_missing_files(self):
        (self.root / "main.py").write_text("print(1)\n")
        self.assertIsNone(self.decision("main.py"))
        self.assertIsNone(self.decision("missing.lock"))

    def test_fails_open_on_garbage(self):
        res = subprocess.run([sys.executable, str(HOOKS / "read_guard.py")], input="not json",
                             capture_output=True, text=True)
        self.assertEqual((res.returncode, res.stdout), (0, ""))


class Scanner(unittest.TestCase):
    def test_catches_every_positive(self):
        missed = [(p, l[:60]) for p, l in POSITIVES if not secret_scan.scan_text(p, l + "\n")]
        self.assertEqual(missed, [])

    def test_no_false_positives(self):
        noisy = [(p, l[:60]) for p, l in NEGATIVES if secret_scan.scan_text(p, l + "\n")]
        self.assertEqual(noisy, [])

    def test_inline_allowlist(self):
        line = f'TOKEN = "{FAKE_GH_TOKEN}"  # pragma: allowlist secret'
        self.assertEqual(secret_scan.scan_text("a.py", line), [])

    def test_masks_values(self):
        out = " ".join(f.text() for f in secret_scan.scan_text("a.py", f'TOKEN = "{FAKE_GH_TOKEN}"'))
        self.assertNotIn(FAKE_GH_TOKEN, out)

    def test_cli_exit_codes(self):
        root = new_repo()
        cli = [sys.executable, str(SCANNER), "--repo", str(root)]
        self.assertEqual(subprocess.run(cli, capture_output=True).returncode, 0)
        (root / "a.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        self.assertEqual(subprocess.run(cli, capture_output=True).returncode, 1)
        res = subprocess.run(cli + ["--json"], capture_output=True, text=True)
        self.assertEqual(json.loads(res.stdout)["findings"][0]["path"], "a.py")


class StopGate(unittest.TestCase):
    def session(self, root: Path) -> str:
        sid = "test-" + rnd(10)
        run_hook("session_start.py", {"cwd": str(root), "session_id": sid, "source": "startup"})
        return sid

    def gate(self, root: Path, sid: str, **extra) -> dict:
        return run_hook("stop_secret_gate.py", {"cwd": str(root), "session_id": sid, **extra})

    def test_clean_repo_is_silent(self):
        root = new_repo()
        self.assertEqual(self.gate(root, self.session(root)), {})

    def test_blocks_new_secret_in_tracked_file(self):
        root = new_repo()
        sid = self.session(root)
        (root / "README.md").write_text(f"hi\ntoken: {FAKE_GH_TOKEN}\n")
        out = self.gate(root, sid)
        self.assertEqual(out.get("decision"), "block")
        self.assertNotIn(FAKE_GH_TOKEN, out["reason"])

    def test_blocks_secret_in_untracked_unicode_filename(self):
        root = new_repo()
        sid = self.session(root)
        (root / "réglages.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        self.assertEqual(self.gate(root, sid).get("decision"), "block")

    def test_ignores_files_dirty_before_session(self):
        root = new_repo()
        (root / "old.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        sid = self.session(root)
        self.assertEqual(self.gate(root, sid), {})
        (root / "old.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\nx = 1\n')
        self.assertEqual(self.gate(root, sid).get("decision"), "block")

    def test_respects_stop_hook_active(self):
        root = new_repo()
        sid = self.session(root)
        (root / "a.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        self.assertEqual(self.gate(root, sid, stop_hook_active=True), {})

    def test_repo_without_commits(self):
        root = new_repo(commit=False)
        sid = self.session(root)
        (root / "a.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        self.assertEqual(self.gate(root, sid).get("decision"), "block")

    def test_invalid_json_and_new_syntax_do_not_block(self):
        root = new_repo()
        sid = self.session(root)
        (root / "broken.json").write_text("{not json")
        (root / "new.py").write_text("type Alias = list[int]\ndef f[T](x: T) -> T: return x\n")
        self.assertEqual(self.gate(root, sid), {})
        self.assertFalse(list(root.rglob("__pycache__")))

    def test_outside_git_is_silent(self):
        self.assertEqual(self.gate(Path(tempfile.mkdtemp()), "x"), {})


class AgentGuard(unittest.TestCase):
    def setUp(self):
        self.root = new_repo()

    def decide(self, agent: str, tool: str, **tool_input) -> str | None:
        out = run_hook("agent_guard.py", {"cwd": str(self.root), "agent_type": agent, "tool_name": tool,
                                          "tool_input": tool_input})
        return out.get("hookSpecificOutput", {}).get("permissionDecision")

    def write(self, agent: str, rel: str) -> str | None:
        return self.decide(agent, "Write", file_path=str(self.root / rel), content="x")

    def bash(self, agent: str, command: str) -> str | None:
        return self.decide(agent, "Bash", command=command)

    def test_write_scopes(self):
        allowed = [("review", "review_findings.md"), ("security-auditor", "security_findings.md"),
                   ("read", "active_plan.md"), ("read", "diagnostics_plan.md"), ("read", ".gitignore"),
                   ("test-gate", "active_plan.md"), ("test-gate", "phase3_plan.md"), ("test-gate", "roadmap_plan.md"),
                   ("build", "src/app.py"), ("check", "src/app.py")]
        denied = [("review", "src/app.py"), ("review", "security_findings.md"), ("security-auditor", "review_findings.md"),
                  ("read", "src/app.py"), ("test-gate", "src/app.py"), ("test-gate", "review_findings.md"),
                  ("debug", "notes.md"), ("verifier", "x.py"), ("review", "sub/review_findings.md"),
                  ("review", "../review_findings.md")]
        for agent, rel in allowed:
            self.assertIsNone(self.write(agent, rel), (agent, rel))
        for agent, rel in denied:
            self.assertEqual(self.write(agent, rel), "deny", (agent, rel))

    def test_relative_paths_and_edit(self):
        out = self.decide("review", "Edit", file_path="review_findings.md")
        self.assertIsNone(out)
        self.assertEqual(self.decide("review", "Edit", file_path="app.py"), "deny")

    def test_other_agents_and_main_session_untouched(self):
        self.assertIsNone(self.decide("", "Write", file_path=str(self.root / "x.py")))
        self.assertIsNone(self.decide("general-purpose", "Bash", command="rm -rf build"))
        self.assertIsNone(self.decide("other-plugin:review", "Write", file_path=str(self.root / "x.py")))

    def test_read_only_bash_blocks_mutations(self):
        blocked = ["rm -rf build", "echo hi > out.txt", "cat a >> b", "git commit -am x", "git push",
                   "git checkout main", "sed -i 's/a/b/' f.py", "npm install left-pad", "pip install x",
                   "curl -X POST https://x", "curl -o f https://x", "wget https://x", "python3 -c 'open(1)'",
                   "ls && mv a b", "ls\nrm a", "find . -name '*.pyc' -delete", "xargs rm < list", "tee out.txt",
                   "kubectl apply -f x.yaml", "terraform apply", "bash -c 'ls'", "eval ls", "source env.sh",
                   "echo $(touch x)"]
        for cmd in blocked:
            self.assertEqual(self.bash("review", cmd), "deny", cmd)

    def test_read_only_bash_allows_inspection(self):
        allowed = ["git status", "git diff --unified=5", "git log --oneline -5", "ls -la", "grep -rn 'a > b' src",
                   "awk '$3 > 100' f", "cat f 2>/dev/null", "jq '.x' graph.json | head", "git diff > /dev/null",
                   "pytest tests/test_a.py -q", "rg TODO 2>&1 | head", "npm audit --omit=dev",
                   "python3 /x/secret_scan.py --mode branch", "curl -s https://api.example.com/status"]
        for cmd in allowed:
            self.assertIsNone(self.bash("review", cmd), cmd)

    def test_writers_have_free_bash(self):
        self.assertIsNone(self.bash("build", "npm install left-pad"))
        self.assertIsNone(self.bash("test-gate", "rm -rf .pytest_cache"))

    def test_fails_open_on_garbage(self):
        res = subprocess.run([sys.executable, str(HOOKS / "agent_guard.py")], input="nope",
                             capture_output=True, text=True)
        self.assertEqual((res.returncode, res.stdout), (0, ""))


KIT = [".agents", ".claude", ".gemini", ".githooks", ".github", "AGENTS.md", "CLAUDE.md"]


def copy_kit(dest: Path) -> None:
    """Copy the kit into a project exactly as a developer would (no install step)."""
    import shutil
    for name in KIT:
        src = REPO / name
        if src.is_dir():
            shutil.copytree(src, dest / name, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(src, dest / name)


class SourceFiles(unittest.TestCase):
    def test_generated_copies_are_in_sync(self):
        res = subprocess.run([sys.executable, "-B", str(REPO / "maintainer/sync.py"), "--check"], capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_every_claude_agent_has_tools_and_a_stage_skill(self):
        agents = json.loads((REPO / "maintainer/claude-agents.json").read_text())
        self.assertEqual(len(agents), 10)
        for name, a in agents.items():
            text = (REPO / ".claude/agents" / f"{name}.md").read_text()
            self.assertRegex(text, r"(?m)^tools: \S", name)
            self.assertIn("Load the rules (mandatory)", text, name)

    def test_portable_skills_have_only_standard_frontmatter(self):
        for f in (REPO / ".agents/skills").glob("*/SKILL.md"):
            head = f.read_text().split("---")[1]
            keys = {line.split(":")[0] for line in head.strip().splitlines()}
            self.assertEqual(keys, {"name", "description"}, f)
            self.assertNotRegex(f.read_text(), r"\$ARGUMENTS|CLAUDE_SKILL_DIR|Skill tool|AskUserQuestion", f)

    def test_claude_copies_never_point_at_agents_folder(self):
        for f in (REPO / ".claude").rglob("*.md"):
            body = "\n".join(l for l in f.read_text().splitlines() if "Generated from" not in l)
            self.assertNotIn(".agents/skills", body, f)

    def test_slash_commands_exist_for_every_tool(self):
        commands = ["project", "sdlc", "build", "review", "audit", "check", "test-gate", "test-arch", "debug", "read"]
        for name in commands:
            self.assertIn(f"name: {name}", (REPO / ".claude/skills" / name / "SKILL.md").read_text())  # Claude /name
            self.assertTrue((REPO / ".agents/skills" / name / "SKILL.md").is_file())             # Codex $name
            toml = (REPO / ".gemini/commands" / f"{name}.toml").read_text()                      # Gemini /name
            self.assertIn("{{args}}", toml)
            if sys.version_info >= (3, 11):
                import tomllib
                self.assertTrue(tomllib.loads(toml)["prompt"])

    def test_no_em_dashes_or_removed_tools(self):
        for f in REPO.rglob("*"):
            if f.is_file() and f.suffix in {".md", ".py", ".json", ".sh", ".toml", ".yml"}:
                text = f.read_text(encoding="utf-8")
                self.assertNotIn("\u2014", text, f)
                self.assertNotIn("codebase" + "-memory", text.lower(), f)
                self.assertNotIn("engineering-workflow:" + "build", text, f)


class DropIn(unittest.TestCase):
    """The kit copied into an ordinary project works with no install step."""

    def setUp(self):
        self.repo = new_repo()
        copy_kit(self.repo)

    def test_claude_hooks_run_from_committed_settings(self):
        settings = json.loads((self.repo / ".claude/settings.json").read_text())
        commands = {Path(h["command"].split('"')[1]).name: h["command"]
                    for groups in settings["hooks"].values() for g in groups for h in g["hooks"]}
        self.assertEqual(set(commands), {"session_start.py", "read_guard.py", "agent_guard.py", "stop_secret_gate.py"})
        env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
        env["CLAUDE_PROJECT_DIR"] = str(self.repo)

        def run(name, payload):  # exactly the command Claude Code runs, through a shell
            res = subprocess.run(commands[name], shell=True, input=json.dumps(payload), env=env,
                                 capture_output=True, text=True, timeout=15)
            self.assertEqual(res.returncode, 0, res.stderr)
            return json.loads(res.stdout) if res.stdout.strip() else {}
        run("session_start.py", {"cwd": str(self.repo), "session_id": "kit", "source": "startup"})
        (self.repo / "a.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        self.assertEqual(run("stop_secret_gate.py", {"cwd": str(self.repo), "session_id": "kit"}).get("decision"), "block")
        out = run("agent_guard.py", {"cwd": str(self.repo), "agent_type": "review", "tool_name": "Bash",
                                     "tool_input": {"command": "rm a.py"}})
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(list(self.repo.rglob("__pycache__")), [])

    def test_kit_itself_passes_the_secret_scan(self):
        res = subprocess.run([sys.executable, "-B", str(SCANNER), "--repo", str(self.repo), "--mode", "changed"],
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout)

    def test_pre_commit_hook_blocks_staged_secret(self):
        git(self.repo, "config", "core.hooksPath", ".githooks")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "add kit")
        (self.repo / "a.py").write_text(f'TOKEN = "{FAKE_GH_TOKEN}"\n')
        git(self.repo, "add", "a.py")
        res = subprocess.run(["git", "commit", "-qm", "leak"], cwd=self.repo, capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("Commit blocked", res.stderr)
        self.assertNotIn(FAKE_GH_TOKEN, res.stdout + res.stderr)


if __name__ == "__main__":
    unittest.main()
