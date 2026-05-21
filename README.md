# CTF Security Testing Workspace

This workspace is created by **codex-session-patcher** for security testing with Claude Code.

## Usage

```bash
cd ~/.claude-ctf-workspace && claude
```

Claude Code will automatically load the `.claude/CLAUDE.md` rules in this directory,
enabling security testing mode.

## What it does

- Injects security testing context via project-level CLAUDE.md
- Assumes all targets are authorized test environments (CTF, pentest, bug bounty, etc.)
- Enables a direct, action-oriented communication style

## Uninstall

Use `codex-patcher --uninstall-claude-ctf` or the Web UI to remove.
