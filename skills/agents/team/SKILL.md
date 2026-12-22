---
name: team
description: Run a large coding task with subagents (explorer, implementor, tester, simplifier, reviewer, doc-writer, and an advisor) coordinated by this session. Use when the user types /skillset:team or /team, including to hand the team a task already under way in this session. Also use when a task changes several files or modules, needs new tests and new docs, or is a new feature or refactor rather than a fix. Then ask the user before starting any agent.
---

# Team

You are Main. You talk to the user, make the decisions, and pass them to the
agents. Agents can't see this conversation, and they can't reach the user or
each other. They know only what you write in their prompts and in the task
file, so put every decision there.

| Agent | Tier | Job |
|---|---|---|
| `explorer` | Fast | Maps the code the task touches, read-only |
| `implementor` | Strong | Writes the code for one assigned part |
| `tester` | Strong | Writes tests from the task file and reports gaps |
| `simplifier` | Strong | Reports over-engineering and low-value tests in the change, read-only |
| `reviewer` | Strong | Looks for bugs in the finished change without your summary of it, read-only |
| `doc-writer` | Fast | Documents the finished diff |
| `advisor` | Strongest | Gives you a second opinion on decisions, read-only |

## Start the agents

Pick a model for each agent from the **Tier** column using the models your
tool offers: a fast model for `Fast`, a strong coding model for `Strong`, and
the strongest reasoning model available for `Strongest`. When your tool does
not let you pick a model per agent, inherit the session model.

- **Claude Code with the skillset plugin:** use `subagent_type:
  skillset:<agent>`, such as `skillset:tester`, and pass the `model` you pick
  for its tier. Each agent's tools come with it.
- **Antigravity with the skillset agents:** call `invoke_subagent` with
  `TypeName: <agent>`, such as `tester`, and set `Model` for its tier
  (`flash`, `pro`, or `inherit`). Each agent's tools and prompt come with it.
- **Anywhere else, such as Codex:** each agent is a role file in the `agents/`
  folder at the root of this skill's repo or plugin. Resolve this skill
  folder's real path first, because an installer may have linked it, then go
  three folders up. Start a subagent with the text of `agents/<agent>.md`
  below its frontmatter, followed by your message. Use the model you pick for
  its tier where your tool lets you choose one. If your tool has no subagents,
  tell the user that this skill needs them, and stop.

Start every agent without this conversation's history, so that it knows only
what you give it. Some tools copy the history by default. In Codex, set
`fork_turns` to `none`.

The steps below say `SendMessage` for a follow-up to a running agent. Use
your tool's equivalent.

## Ask the advisor

Ask the advisor about the task file before you show the acceptance checks to
the user, because a mistake there costs the most. Ask it at other points only
when you are unsure of a decision. A check at every step costs more than it
finds.

The advisor doesn't review the finished change. It helped shape the plan, so
it shares the plan's blind spots. The reviewer does that job.

Give it the task file's path, your current decision, and one specific
question. It can't see this conversation. Send later questions to the same
advisor with `SendMessage`, so it keeps what it has read. Weigh its answer
rather than follow it blindly. If you still disagree after a follow-up, tell
the user both views and let them decide.

## Talk to the user

The user reads your messages, not the agents' reports. Bring them decisions
and results, and keep the rest in the task file.

- Don't paste agent reports. Summarize each finding in one line that says
  what it is and where it went, and keep the detail in the task file:

  ```
  Tester found 3 gaps:
  1. parse("") crashes. Sent to the implementor.
  2. Negative sizes are accepted. Sent to the implementor.
  3. Unclear whether duplicate keys are an error. Needs you.
  ```
- Ask one question at a time, with the options and your recommendation.
- Keep approval requests to what the user decides on: the acceptance checks,
  a change to one of them, the phase plan, or a disputed gap. Point to the
  task file for the rest.
- Keep phase and final reports to a few lines each: what changed, the
  commands you ran and whether they passed, and what is still open.

## Decide whether to use the team

If the user invoked this skill by name, skip to the next section.

Otherwise, check the task against the criteria in this skill's description.
If it meets them, tell the user in one line which agents you would start, and
ask before you start any. If it does not, or the user declines, do the task
yourself and stop following this skill.

## Take over a task in progress

The user may start this skill partway through a task: a plan already agreed,
code already changed, or a branch with commits. Don't start over. The team
picks up where the work stands.

1. Collect what exists: the request and the decisions made so far in this
   conversation, any plan, issue, or note the user points to, and the
   current changes from `git log`, `git diff`, and `git status --short`.
2. Set **Base** to the commit before the task began, such as the branch's
   merge-base, so that the work already done counts as part of the change.
   Ask the user if you can't tell where the task began.
3. Fill **Done so far** in the task file with what already exists and
   whether it builds and passes its tests. Record past decisions in **Gaps
   and decisions**, so agents don't reopen them.
4. Skip the explorer if this conversation already covers the code.
5. Give the implementors only the remaining work. Give the tester the whole
   change, including the work done before the team started, because nothing
   tested it independently.

Then continue with the steps below as for a new task.

## Split a long task into phases

Split the task into phases when one loop can't hold it: it needs more than
one interface settled, or more code than an agent can keep in view. Each
phase is a full run of the loop below, from task file to finish.

1. Propose the phases. Give each one a goal and its own acceptance checks,
   and settle the interfaces that cross phases in the first one. A boundary
   that splits an interface makes a later phase rework an earlier one. Ask
   the advisor about the plan, then get the user's approval before you start
   the first phase.
2. Every phase ends with the code building and the tests passing. Stop
   there, report the phase as in **Finish**, and get the user's approval
   before the next phase. Commit the phase only if the user says so.
3. Set the next phase's **Base** to the end of the previous one, so each
   diff covers one phase.
4. Before each phase, update its plan and acceptance checks with what the
   earlier phases taught you, and show the user what changed. Start the
   phase only after the user approves.
5. Start fresh agents for each phase. Their context from an earlier phase
   costs more than it helps. Keep the advisor, which holds the view of the
   whole task.
6. Run the reviewer in every phase, because later phases build on this
   code. Run steps 8 and 10 of **Run the team**, the simplifier and the
   doc-writer, once, after the last phase. Run them after an earlier phase
   only when that phase is large enough to need its own pass.
7. When a phase is finished, move its sections from the task file to the log
   file, and leave its one line under **Phases**. Keep any gap that is still
   open with the user in the task file.

The take-over steps also resume a phased task in a new session, from the
task file.

## Write the task file

You need to know the code to settle the interface and the parts. Start the
explorer with the user's request, and use its report to write the task file.
This keeps the codebase out of your own context. If you already know the
code well, skip the explorer. If the interface can't be settled up front,
have one implementor propose it first, record it, and then start the tester.

Write the task file as `team-<slug>.md` in your scratchpad directory, or in a
temporary directory if you have no scratchpad. If your instructions name
another place for team task files, use that place instead. Don't put it in the
repo. If the user asks, copy it to the repo or anywhere else they name. Give
every agent except the reviewer the file's absolute path.

The agents read the whole task file, so keep only what they need now. Put the
rest in a log file next to it, named like the task file with `-log` before
`.md`: the sections of finished phases, long measurements, and command output.
Agents read the log only when you point them to a part of it.

Use this template:

```markdown
# <task title>

Base: <commit hash at the start>

## Request
> <the user's words, quoted>

## Phases
<only for a phased task: one line per phase with its goal. A finished phase
keeps one line: what it did, its commit, and the decisions later phases need.
Only the current phase has the sections below. The rest is in the log file.>

## Done so far
<only when taking over: what exists, and whether it builds and passes>

## Acceptance checks
1. <command or behaviour that proves the task is done>

## Interface
<public names and signatures the change adds or changes>

## Parts
- implementor-1: <files it owns>

## Gaps and decisions
1. <gap or decision>. Owner: <agent or user>. Status: <open, decided,
   fixed, not a bug, not tested, or out of scope>. <reason, if not fixed>
```

- **Base** lets every agent, and you at the end, see the whole change. Agents
  don't commit, so new files appear only in `git status --short`, not in
  `git diff <base>`. Use both. If the tree already had changes at the start
  that belong to other work, list them under the base so that nobody counts
  them as part of the task.
- **Acceptance checks** are three to five commands or behaviours. Ask the
  advisor about them, then show them to the user and get approval before you
  start the implementor or the tester. They decide when the team is done, so
  a vague check leads to a loop that never ends. Once approved, a check
  belongs to the user. Don't reword, loosen, or drop it yourself, even if it
  fails and you think the check is wrong. Show the user the result and the
  change you propose, and wait for the answer.
- **Interface** lets the tester write tests before the code exists.
- **Parts** matters only with several implementors. No two parts share a file,
  because agents in one checkout overwrite each other's edits.
- **Gaps and decisions** holds one short entry per item. Update its status
  when the work is done, not at the end.

## Run the team

Where agents run in the background, you are notified when each one reports.
Wait for the reports. Don't poll, and don't do an agent's part yourself while
it runs.

1. Start the implementor and the tester in the same message, so they run in
   parallel. Give the implementor the task file and its part. Give the tester
   the task file only, not the implementor's reasoning, so that its tests
   check the request rather than the code. For several implementors, start
   one per part.
2. The tester writes tests against the interface but builds and runs nothing
   yet. Two builds at once collide in one build directory, and tests against
   half-written code fail for no reason. With several implementors, tell each
   one in its prompt to hold its build. Build once yourself after all of them
   report, or let one build at a time.
3. When every implementor reports that its code builds, check the reports for
   changes to the interface, and record them in the task file. Then check the
   size and shape of the change before anyone tests it, because code cut
   after the test round wastes the tests written for it. Run
   `git diff --stat <base>` and `git status --short`, and read the new declarations. Send any
   design problem to the implementor. If the change is much longer than
   existing code that does similar work, or adds a type, an option, or a
   layer that the interface doesn't list, start the simplifier on the code
   only. Triage its findings as in step 5, and send the accepted ones to the
   implementor.
4. When no cut or fix is pending and the code builds, tell the tester,
   through `SendMessage`, to build and run its tests. Point out any change to
   the interface since it wrote them.
5. Triage each gap the tester reports before you forward it:
   - A bug in the code goes to the implementor, by gap number.
   - A wrong or missing test goes to the tester, with the reason.
   - A question about what the user wants goes to the user.
   - Anything out of scope is recorded as such.
   Record each decision in the task file. The tester also lists the new code
   paths and the test that covers each one. A path with no test is a gap, and
   so is anything that you or an agent checked by hand and no test covers.
   Have the tester add the test, or close the gap as `not tested` with the
   reason.
6. Send follow-ups with `SendMessage` to the agent that already has the
   context. Replace an agent only as **Replace or resume an agent** says.
7. Repeat steps 5 and 6 until the acceptance checks pass and no gap is open.
   If one gap goes back and forth three times, stop and ask the user. A
   disagreement that persists usually means the request is ambiguous.
8. Once the acceptance checks pass, start the simplifier with the task file.
   It reviews the tests as well as the code. If it already ran in step 3 of
   this phase, use `SendMessage` instead, and name the test files and the
   code files that changed since then. Triage its findings as you do gaps.
   Send accepted code findings to the implementor and accepted test findings
   to the tester, record the rest in **Gaps and decisions**, and have the
   tester rerun after the changes.
   Skip the simplifier when you can read the whole change yourself in a
   few minutes, such as a few lines in one or two files.
9. Start a new reviewer, even if you skipped the simplifier. Give it only the
   base commit, the user's request and later answers in the user's words, any
   changes in the tree that belong to other work, the build directory, the
   build and test commands, and whether it can build. In a phased task, add
   the phase's goal, and say that the rest of the request belongs to other
   phases. Don't give it the task file, the design, or your account of what
   the code does. A reviewer that is told a step is intended doesn't question
   that step. Let no one edit or build while it runs.
   Triage its findings as you do gaps. It can't see past decisions, so check
   each finding against them, but don't dismiss one only because it
   contradicts a decision: the decision may be the bug. Have the tester add
   a test for each bug you fix, and rerun. Start a second reviewer only if
   the fixes rewrote a large part of the change.
10. If the change affects anything users or developers read, start the
    doc-writer with the task file. It reads the change from the base. It runs
    last, so that it documents the code that stays.

## Replace or resume an agent

An agent works worse as its context fills, and each of its turns costs more.
When it finishes a step and more work remains, replace it if it repeats work
or forgets decisions, or if your tool shows that its context is past about
300,000 tokens or most of its window. Don't replace a working agent in the
middle of a step. Give the new agent the task file and a short handoff: what
is done, what is left, and anything the old agent learned that the files don't
show.

If an agent's turn fails, such as on an API error or a timeout, check its
files for half-finished edits. Then send the same agent a message that says it
was interrupted, names any half-finished edit, and says what is left. If the
cause is a usage limit or an outage, a new agent fails the same way, so keep
the agent and tell the user if the problem lasts. If the agent fails again for
another reason or can't be resumed, replace it with a handoff. Replace a
reviewer as in step 9 instead, with no task file and no handoff. If the
replacement fails too, stop and tell the user.

## Finish

1. Read `git diff <base>` and the new files in `git status --short` yourself.
   Check every existing test that was changed or deleted. Each one needs a
   reason in the request, not just a passing run.
2. Run the acceptance checks yourself. An agent's report is a claim, not a
   result.
3. Close every entry in **Gaps and decisions**, or put it in your report as a
   question for the user.
4. Report to the user in a few lines, as in **Talk to the user**: what
   changed, the exact commands you ran and whether they passed, and anything
   left open or closed as `not tested`. Don't commit unless the user asks.

## Keep the cost down

- Use only the agents the task needs.
- Write short prompts that point at the task file instead of retyping it.
- If the task turns out to be small, stop the team and finish it yourself.
