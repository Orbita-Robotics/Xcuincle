# Repository setup

## Local: pre-commit hooks (every contributor, once)

```bash
make hooks            # = uvx pre-commit install --hook-type pre-commit --hook-type commit-msg
pre-commit run --all-files   # optional: check everything now
```

What runs on `git commit`:

| Hook | Purpose |
|---|---|
| trailing-whitespace, end-of-file-fixer | Whitespace hygiene (auto-fixes) |
| check-yaml, check-json, check-merge-conflict | Broken files and leftover conflict markers |
| check-added-large-files (500 kB), detect-private-key | Keep binaries and secrets out |
| no-commit-to-branch | No direct commits to `main`: use a branch and a PR |
| ruff (`backend/`) | Python correctness lint (pyflakes + basic errors) |
| frontend typecheck | `tsc --noEmit` when frontend files change (needs `npm install`) |
| no-ai-attribution (commit-msg) | Rejects `Co-Authored-By:` trailers and "Generated with ..." lines |
| conventional-pre-commit (commit-msg) | `feat(scope): ...`, `fix: ...`, `docs: ...`, etc. |

Hooks can be skipped locally (`--no-verify`), so CI runs the same checks (`pre-commit` job).

## GitHub: require a review before merging to `main`

This needs **repo admin** rights, so an organisation admin has to do it once. Two ways:

**A. Import the ruleset (fastest).** Settings -> Rules -> Rulesets -> New ruleset -> *Import a ruleset*
-> upload `docs/github-ruleset-main.json`. Or from a terminal, as an admin:

```bash
gh api -X POST repos/Orbita-Robotics/Xcuincle/rulesets --input docs/github-ruleset-main.json
```

It applies to the default branch and:
- requires a pull request with **1 approving review** (stale approvals are dismissed when new commits are pushed);
- blocks force pushes and branch deletion;
- has no bypass actors, so nobody (admins included) merges without review.

**B. By hand.** Settings -> Branches -> Add branch ruleset (or classic rule) for `main`:
*Require a pull request before merging* -> *Required approvals: 1* -> *Dismiss stale approvals*; also tick
*Block force pushes*.

Notes:
- A PR author cannot approve their own PR, so every change needs a second person.
- Recommended extra (not in the file, because it needs the check names to exist first): under
  *Require status checks to pass*, add `pre-commit`, `backend`, `frontend` and `e2e`.
