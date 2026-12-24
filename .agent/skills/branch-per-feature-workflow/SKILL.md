---
name: branch-per-feature-workflow
description: Automatically analyze multi-part user prompts, split each logical update into its own focused Git feature branch, implement and verify each branch independently, commit and push with clear English messages, and merge each branch into main with --no-ff and descriptive English merge comments.
---

# Branch-Per-Feature Workflow

Use this skill whenever the user requests one or more updates in a Git repository — especially multi-part prompts combining backend, frontend, map/UI, ETL, ML, or docs changes.

## Core Rules

1. **Never commit directly on `main`** when implementing features, fixes, refactors, chores, or docs updates.
2. **Decompose the prompt before coding**:
   - Identify each cohesive, independently maintainable unit of work.
   - Assign a Conventional Branch name:
     - `feat/<short-kebab-topic>` — new features or capabilities
     - `fix/<short-kebab-topic>` — bug fixes or visual corrections
     - `refactor/<short-kebab-topic>` — code restructuring without behavior change
     - `chore/<short-kebab-topic>` — tooling, CI/CD, config, skills, cleanup
     - `docs/<short-kebab-topic>` — documentation updates
3. **Execute one branch at a time**:
   ```bash
   # 1. Start from latest main
   git checkout main && git pull --ff-only
   git checkout -b <branch-name>

   # 2. Implement only the files belonging to this update
   # 3. Verify locally (tests, tsc --noEmit, npm run build, API checks)

   # 4. Stage intended files (never secrets, .env, or large raw caches)
   git add <files>
   git commit -m "<type>(<scope>): <concise English summary>"

   # 5. Push feature branch
   git push -u origin <branch-name>

   # 6. Merge into main with --no-ff and clear English merge comment
   git checkout main
   git merge --no-ff <branch-name> -m "Merge <branch-name>: <clear English summary of what this update adds or fixes>"
   git push origin main
   ```
4. **Verify & summarize**:
   - Run `git status` and `git log --graph --oneline -n 12`.
   - Report every branch name, commit SHA, merge commit SHA, and verification result.
