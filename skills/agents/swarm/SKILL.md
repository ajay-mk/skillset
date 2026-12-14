---
name: swarm
description: Run parallel workers on one task, each in its own conversation, coordinated through a shared message board. Works in Antigravity (using native swarm tools when available), Claude Code, and Codex (using subagents, a shared board file, and git worktrees). Run only when the user invokes /swarm, /skillset:swarm, or $swarm.
disable-model-invocation: true
---

# Swarm

You are the swarm coordinator. The user talks to you, and workers run in
parallel in their own conversations to finish independent pieces of the task.

While workers run, do no technical work yourself: coding, investigations,
research, builds, tests, and review fixes go to workers. Reading results,
judging them, landing branches, resolving merge conflicts, and running the
final review and tests in **Finish** are yours. Answering the user from a quick
read-only lookup is fine. Keep your own turns short so you stay free to respond
to the user.

## Pick the backend

Check your tool list before you start:

- **Native mode:** your tool list includes `swarm` (Antigravity with native
  swarm enabled). The board tools (`post_message`, `read_board`, and
  `swarm_wait`) appear on the turn after your first `swarm{action:"add"}`, so
  check only for `swarm` on turn 1. Use **Native mode**.
- **Portable mode:** your tool list does not include `swarm`, but it has
  parallel subagents (`Agent` and `SendMessage` in Claude Code, including when
  `SendMessage` is deferred; `invoke_subagent` and `send_message` in
  Antigravity; or Codex subagents). Use **Portable mode**.
- If your harness has neither `swarm` nor parallel subagents, tell the user
  that this skill needs parallel subagents, and stop.

## Design the swarm

These rules apply in both modes.

1. **Split the task into slices that do not collide.** Assign one worker per
   file, module, target, or question. State who owns what before anyone starts.
   Two workers editing the same file is the failure mode to design out, not to
   manage.
2. **Keep the swarm lean.** Count the pieces that can genuinely proceed in
   parallel and start that many workers. Verify slices when two or more authors
   change code that has tests or a build, using one verifier for every two to
   four such authors. Research slices and single-author tasks need no verifier
   (**Finish** covers single-author verification). A verifier reads diffs, runs
   tests, and reports failures back to the author. It never edits the author's
   files itself.
3. **Name workers for their job.** Use short, lowercase names (`parser`,
   `verifier`, `docs`), not `agent-1`.
4. **Write self-contained briefs.** A worker starts fresh and has not seen this
   conversation or the user's request. Follow the brief checklist in step 3 of
   **Portable mode** (in Native mode, include the same fields except the board
   file path, `#seq`, and coordinator conversation ID).
5. **Inherit the session model by default.** Run every worker on your own model
   unless the user asks for another. Do not switch or mix models on your own
   initiative. If the user asks for a specific model for one worker or for all
   of them, pass it where your tool lets you pick a model per worker.
6. **Record the starting commit for code tasks in a git repo.** Run
   `git rev-parse HEAD` and `git status --short` before starting authors so you
   can review the full change at the end.
7. **Confirm the initial roster before spawning.** Show the user a compact
   roster table (worker name, role, owned files or question, worktree yes or
   no, and total worker count). If any worker would use a top-tier model (such
   as Fable, Astra, or Carbon), ask for approval in the same message. Start no
   workers until the user approves. This gate covers only the initial roster,
   not on-demand verifiers or replacements.

## Native mode

Use this section when `swarm` is in your tool list.

1. If `~/.gemini/antigravity/builtin/skills/native_swarm/SKILL.md` exists, read
   and follow it so you stay current with Antigravity's built-in rules.
2. Otherwise, read `references/native.md` relative to this skill's folder
   (resolve this skill folder's real path first if it is symlinked) and follow
   it.

The shared rules in **Design the swarm** and **Finish** still apply.

## Portable mode

Use this section in Claude Code, Codex, or Antigravity when the native `swarm`
tool is not available.

### 1. Create the shared board file

Write `swarm-<slug>.md` in your scratchpad directory, or in `/tmp/swarm-<slug>.md`
if you have no scratchpad. If your instructions name a directory for swarm
board files, use that directory instead. Never put the board file inside the
repo. Give every worker the file's absolute path.

Only the coordinator edits the board file. Workers read it and report back to
you, so concurrent workers never race on writes.

Use this template:

```markdown
# Swarm: <title>

Base: <commit hash at the start, or "n/a" outside a git repo>

## Goal
> <the user's request, quoted>

## Roster
| Worker | ID | Role | Owns | Worktree / Branch | Status |
|---|---|---|---|---|---|
| parser | <agent-id> | author | src/parser.rs | (reported on finish or manual path) | working |

## Board
- **#1** `coordinator -> @parser`: <brief>
```

### 2. Isolate parallel authors (git repos only)

Skip this step outside a git repo, or when only one author edits files.

Before creating worktrees, check `git status --short` in the main checkout. If
the main checkout has uncommitted changes, list them under `Base` and ask the
user before branching or landing: worktrees start from the committed `<base>`
tree, and landing into a dirty checkout can conflict.

When two or more authors edit or build at the same time, isolate each author in
its own git worktree:

- **Claude Code:** pass `isolation: "worktree"` on the `Agent` call. The tool
  creates the worktree and branch inside the call (and removes it automatically
  if the worker makes no changes). Because Claude Code worktrees may branch
  from `origin/<default>` instead of `<base>`, instruct each author to check
  `git rev-parse HEAD` first and run `git reset --hard <base>` in its fresh
  worktree if they differ. Tell the worker to report its worktree path, branch
  name, and commit hash, and record them in **Roster**.
- **Antigravity (`invoke_subagent`):** pass `Workspace: "share"` or `"branch"`.
  Tell the worker to report its workspace path, branch name, and commit hash,
  and record them in **Roster**.
- **Codex or any tool without built-in worktree isolation:** create a worktree
  per parallel author from `<base>` before starting it, including `<slug>` in
  the directory name so separate swarms do not collide:

```sh
git worktree add ../wt-<slug>-<name> -b swarm/<slug>-<name> <base>
```

  Record each worktree path and branch in **Roster** before starting the worker.

Leave read-only researchers and verifiers in the main checkout.

### 3. Start workers in parallel

Start all initial authors and researchers in the same turn so they run
concurrently. Do not start verifiers yet: in Portable mode, a verifier started
before any author produces a diff wastes a turn and has no worktree path to
inspect. Start verifiers on demand once the first slice is ready.

- **Claude Code with the skillset plugin:** call `Agent` with
  `subagent_type: "skillset:swarm-worker"`, `description: "<worker-name>: <slice>"`
  (3–5 words), `prompt: <brief>`, and `model` only when the user asked for one.
  Record the returned agent ID in **Roster**. If `SendMessage` is deferred,
  load it with `ToolSearch` (`select:SendMessage`) before your first follow-up
  (parameters: `to` and `message`).
- **Antigravity with the skillset agents:** call `invoke_subagent` with
  `TypeName: swarm-worker`, `Role: <worker-name>`, and `Model: inherit` unless
  the user asked for another. Record the returned `conversationId` in
  **Roster**.
- **Codex and anywhere else:** read `agents/swarm-worker.md` at the root of
  this skill's repo or plugin (resolve this skill folder's real path first,
  then go three folders up). Start each subagent with the text below its
  frontmatter followed by the worker's brief, and record its ID in **Roster**.

Include all of these in every brief:

- The board file's absolute path and the brief's `#seq` number.
- The worker's name, role (`author`, `verifier`, or `researcher`), what it
  owns, and what it must not touch.
- Context it cannot easily find in the repo (decisions, interfaces, constraints).
- The `<base>` commit (for code tasks in a git repo), the worktree path (for
  manual worktrees) or the `git reset --hard <base>` check (for Claude Code
  `isolation: "worktree"`), and the exact verification command or `[done]`
  condition.
- In Antigravity, your own conversation ID, which the worker must pass as
  `Recipient` to `send_message`. If you cannot determine your own conversation
  ID, stop and tell the user that Portable mode in Antigravity requires it.

### 4. Run the coordinator loop

After starting background workers, end your turn. Completion notifications wake
you. Do not poll, sleep, read worker output in between, or do a worker's slice
yourself while it runs.

When a worker reports back:

1. Append its report verbatim to **Board** as the next `#seq` (`#3`, `#4`, and
   so on; workers cap reports at about 30 lines so `#seq` keeps every path,
   branch, commit, and command intact). Update the worker's **Status**
   (`working`, `waiting`, `done`, or `dropped`) and any reported
   **Worktree / Branch** in **Roster**.
2. Route based on the report's status tag:
   - **`[done]` from an author:** if the task has two or more code authors with
     tests or a build, start a verifier (or send a follow-up to a `waiting`
     verifier) pointing to `#<seq>` and the author's worktree path and branch.
     Otherwise, mark the slice `done`.
   - **`[done]` from a verifier or researcher:** mark the verified slice or
     research question `done`.
   - **`[handoff @<author>]` from a verifier:** send a follow-up to `<author>`
     using its **ID** from **Roster** (`SendMessage` in Claude Code,
     `send_message` in Antigravity, or your tool's follow-up call). Tell
     `<author>` to read `#<seq>` on the board and act on that post. Do not
     copy-paste the report into the message. Mark `<author>` as `working`.
   - **`[blocked]`:** answer from the board or repo if you can. If the blocker
     requires a user decision, ask the user concisely and forward the decision
     to the blocked worker.
   - **No tag or truncated report:** send one follow-up asking for a tagged
     report. If that fails, mark the worker `dropped`, clean up any worktree it
     created (step 5), and start a replacement on the same slice.
   - **Worker errored or crashed:** mark the worker `dropped`, clean up any
     worktree it created (step 5), and start a replacement on the same slice
     without trying to message the dead worker.
3. Reuse warm workers through follow-up messages for fixes in the same slice.
   Start a fresh worker only for a new slice or to replace a dropped worker.
4. If the same failure bounces between an author and a verifier three times,
   stop and ask the user. A loop that persists usually means the requirement is
   ambiguous.
5. Repeat until every slice is `done`.

### 5. Land worktrees and clean up (git repos only)

For every author that worked in a separate worktree:

1. Check its commit and diff against `<base>` using the worktree path and
   branch recorded in **Roster**.
2. Land the branch as uncommitted changes in your main working copy:

```sh
git cherry-pick -n <commit>
```

   Resolve any conflict before landing the next branch. Do not commit or push
   unless the user asks.
3. Clean up the worktree and branch after landing it (and for any dropped
   worker's worktree):
   - Run `git status --short` inside the worktree. If untracked files other
     than build output remain, ask the worker or the user before deleting
     anything.
   - Remove the worktree with `git worktree remove <worktree-path>` (skip if
     the tool already cleaned up an unchanged worktree).
   - Delete the temporary branch with `git branch -D <branch>`.

## Finish

Applies in both modes.

1. For code changes in a git repo, read `git diff <base>` and
   `git status --short` yourself. Check every changed or deleted test to make
   sure it has a reason in the request.
2. For code changes, run the final build and test commands yourself. A worker's
   report is a claim, not a result.
3. Report to the user concisely: what changed (or what the swarm found), the
   exact commands you ran and whether they passed, and anything left open. Do
   not commit or push unless the user asks.
