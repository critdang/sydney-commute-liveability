# Repository Agent Guidelines

Always follow the **Branch-Per-Feature Workflow** defined in [`.agent/skills/branch-per-feature-workflow/SKILL.md`](.agent/skills/branch-per-feature-workflow/SKILL.md):

1. Analyze every user prompt and split distinct updates into separate, focused Git branches (`feat/*`, `fix/*`, `refactor/*`, `chore/*`, `docs/*`).
2. Never commit directly to `main`.
3. Verify each branch independently before committing with clear English Conventional Commit messages.
4. Push each branch and merge it into `main` using `git merge --no-ff <branch> -m "Merge <branch>: <English summary>"`, then push `main`.
5. Never print, log, or commit secrets (`TFNSW_API_KEY`, `VERCEL_TOKEN`, `.env`).
