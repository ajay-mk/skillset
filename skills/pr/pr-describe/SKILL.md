---
name: pr-describe
description: Draft or refresh a pull request's title and description from the branch diff, then create or edit the PR with gh once the user approves. Use when the user asks for a PR description, title, "write up this PR", "update the PR description after these commits", or as a step of pr-wrap-up.
---

# PR describe

Write the PR text a reviewer needs: what the change does, grouped by area,
with the cross-references that tie it to other PRs. Say only what the diff
and commits show; never invent motivation, impact, or performance claims. If
the reason for a change is not visible, leave it out or ask.

## 1. Gather

- Base and head as in pr-preflight. Existing PR: `gh pr view --json
  number,title,body,url,baseRefName`.
- Read `git log origin/<base>..HEAD` and the full diff, plus enough
  surrounding code to describe behavior, not just file names.
- Collect references: issues and PRs named in commits or branch names, PRs
  whose commits a dependency pin points at. Write them as `owner/repo#N`.
- Use the repo's PR template (`.github/pull_request_template.md` or similar)
  if it has one; it overrides the shape below.

## 2. Draft

**Title:** imperative, specific, under ~72 characters, code identifiers in
backticks. Two changes joined with a semicolon when the PR really has two
parts. No `feat:`/`fix:` prefixes unless the repo uses them.

**Body.** The base structure has four parts. Fit it to the PR: drop the parts
a PR does not need, and add sections when it needs more.

```markdown
## Summary

<A short paragraph: what the PR does as a whole, with cross-references.>

## Changes & Details

- **<Area>:** <what changed there, as behavior>.
- **Pins:** <dependency> `<sha>` (owner/repo#N, which <what it brings>).

<details>
<summary>Further details</summary>

<The long version: how it works, per-area notes, edge cases.>

</details>

## Tests and validation

- <What covers the change, or what was run, and the result>.
```

- **Summary:** one short paragraph, three or four sentences at most. A
  reviewer who reads only this knows what the PR does.
- **Changes & Details:** mostly bullets, one per area a reviewer would look
  at, bold label first; merge mechanical changes into one bullet. Use a
  table for before/after behavior, options, or results, and a diagram or
  figure only as **Diagrams and figures** below allows. No file-by-file
  list.
- **Further details:** a collapsed `<details>` block for the depth most
  reviewers skip: how the implementation works, per-file or per-function
  notes, edge cases handled, long output the user supplied. This is where
  the detailed write-up an agent produces belongs, after the same
  only-what-the-diff-shows check as the rest. Leave a blank line after
  `<summary>` and before `</details>`, or GitHub will not render the
  Markdown inside.
- **Tests and validation:** bullets. Name tests the diff adds or changes and
  what they cover, and commands that were run with their result. Claim a
  pass only for a run you saw or the user reported; otherwise say what
  should be run.

Scale to the PR. A one-line fix can be a sentence of summary and one test
bullet, with no headings. A PR that needs more adds sections after
Changes & Details, such as `## Usage` for a new API, `## Breaking changes`
with migration steps, or `## Follow-ups` when the diff or the user names
them. Limitations or follow-ups appear only if the diff or the user states
them.

**Diagrams and figures:** add one only where a picture explains the change
faster than the bullets do; small or mechanical changes get none. Two kinds
fit in Changes & Details:

- **Mermaid** for a flow, an architecture, a data model, or a state machine
  the change alters. It renders directly on GitHub. If a diagram skill is
  installed (such as `diagram-design`), use it for anything Mermaid draws
  badly.
- **External images** such as plots of benchmarks, timings, or accuracy.
  Plot only data that exists: output the user supplied or a run you saw.
  GitHub needs the image attached in its web editor, so say so and leave a
  placeholder where it goes.

Offer each in one line and draw it only if the user accepts.

**Technical writing and unslop:** if the `technical-writing` skill is
installed (its `SKILL.md` under `~/.agents/skills/technical-writing/` or the
tool's own skills folder), read it before drafting and follow it. If the
`unslop` skill is installed in either place, read it and apply its rules to
the title and body before showing them. The structure above and the repo's
template win where either skill differs; the bold area labels and the
collapsed Further details block stay.

**Drafting model:** if the user's instructions name a model or tool for
drafting prose, have it draft the title and body as they describe. Give it
the structure and rules above with the material from step 1, and check every
claim in its draft against the diff before showing it.

**Refresh:** when updating an existing description after new commits, keep
the user's own edits, change only what the new commits changed, and say what
you changed.

## 3. Post

Show the title and body in chat. Create or edit the PR only after the user
approves, with the body in a temp file (`gh pr create --title ... --body-file
<f>` or `gh pr edit <n> --title ... --body-file <f>`). Use the base from step
1 and open as draft if the user says so. Report the PR URL.
