# Native swarm mode (Antigravity)

Use this reference when `swarm` is in your tool list and
`~/.gemini/antigravity/builtin/skills/native_swarm/SKILL.md` is not present.
The shared rules in `SKILL.md` (approval gate, model choice, and **Finish**)
still apply.

## Start the native swarm

1. **Name the swarm** once you know the goal:
   `swarm{action:"title", title:"the parser rewrite"}`.
2. **Add a worker per slice**, setting `model` when the slice needs a different
   one from yours:

```
swarm{action:"add", name:"parser", workspace:"share",
      brief:"You own src/parser.rs. Make the three failing cases in
             parser_test.rs pass without changing the test. Finish with a
             single commit in your workspace and post @verifier [done] with the
             diff summary and test output when they pass."}
```

   - Pass `workspace:"share"` (or `"branch"` for a full clone) for authors who
     edit or build in parallel. Leave readers and verifiers on `inherit`.
   - Pass `fork:"<member>"` (or `"coordinator"`) when a new worker needs the
     warm context from an existing conversation.
   - Pass `tasks` (one slice per worker) or `n` (identical copies) only when
     the user explicitly asks for a sharded pool (`<name>-1` through
     `<name>-<k>`).
3. **Add companion workers when their skills are installed:**
   - If `swarm_narrator` is in your skill list, add `narrator` in the same turn
     that creates the swarm:

```
swarm{action:"add", name:"narrator",
      brief:"You are this swarm's narrator. Never call post_message;
             your <swarm_worker> posting rules don't apply to you. First load
             the swarm_narrator skill and follow it."}
```

   - If `swarm_monitor` is in your skill list, add `monitor` in the same turn:

```
swarm{action:"add", name:"monitor",
      brief:"You are this swarm's stall monitor. Load the swarm_monitor skill
             and follow it. Post only to break a stall."}
```

   Do not load `swarm_narrator` or `swarm_monitor` yourself. Do not brief them,
   assign them work, or kill them unless the user asks.
4. **End the creation turn.** `post_message`, `read_board`, and `swarm_wait`
   appear on the turn after the first `swarm{action:"add"}`. End your reply
   with the `open_board` value from your latest `add` or `status` result on its
   own line, if non-empty. Repeat that line whenever the user asks what the
   swarm is doing (call `swarm{action:"status"}` if none is in view). Never
   write a board link or command yourself.

## Run the native loop

1. Call `swarm{action:"status"}`. Every `waiting` or `stopped` worker (except
   `narrator` and `monitor`) is idle capacity.
2. Assign work by `@name` with `post_message`. Refer to earlier board posts by
   sequence number (`#4`) instead of copy-pasting one worker's report into
   another worker's prompt.
3. Instruct workers to `@mention` only the peer who acts next (`author` and
   `verifier` hand off directly). Tell them to `@mention` `@coordinator` only
   when the final deliverable is ready, on a blocker, or when no next peer
   exists.
4. Ending a turn already parks you, so do not call `swarm_wait` on a turn that
   answers the user. Call `swarm_wait{since:<last_seq>}` only to park with
   nothing to say, and never poll `read_board` in a loop. Pass the highest
   sequence number you have read as `since`. Pass `mentions_only:false` when
   you want to wake for all board activity (such as peer-to-peer handoffs).
5. On wake, call `read_board{since:<last_seq>}`, judge what came back, and
   either accept it, send it back, or pass it on.
6. If the `swarm` tool supports `channel` and the swarm has more than about
   eight workers or two independent work areas, split the board into channels:
   - Create an area channel with `swarm{action:"channel", op:"create",
     channel:"<area>", topic:"..."}`.
   - Assign workers to it with `add{..., channels:["<area>"]}`, or move them
     with `op:"subscribe"` and `op:"unsubscribe"`.
   - Post and read area traffic with `post_message{channel:"<area>", text}` and
     `read_board{channel:"<area>"}` (or `channel:"*"` for everything). Keep
     `main` for cross-area decisions.
   - Use `@#<area>` for cross-area asks instead of `@all`, and call
     `op:"archive"` when an area finishes.

## Native lifecycle and quota

- **`kill` is permanent and deletes workspaces.** Land a worker's branch before
  calling `swarm{action:"kill", name}`: use `git cherry-pick -n <commit>` to
  keep changes uncommitted in your working copy, or merge/upload only when the
  user asks. Never push to a remote unless the user asks.
- **Orphan helpers and retired names.** Killing a worker does not kill helpers
  that worker added; kill any helpers it leaves behind. Killed names cannot be
  reused, so replacements use `<name>-2`, `<name>-3`, and so on (including
  `narrator-2` and `monitor-2`).
- **Quota exhaustion.** Call `swarm{action:"models"}` to check live
  `quota_remaining` and `quota_resets`. If a worker's turn fails on quota, do
  not kill and re-add it. Wait until it is `waiting`, switch its model with
  `swarm{action:"model", name, model}` (leaving `model` off uses your own
  model), and tell the user which model ran out and what you switched to. A
  member that failed on quota stays idle until you switch its model or
  `@mention` it after quota returns.
- **Narrator feedback.** If you added a narrator and the user comments on the
  Overview, relay it in one post as `@narrator user feedback: <verbatim words>`
  (writing member names without `@`).
- **Monitor stalls.** If you added a monitor, act on `@coordinator [stall]` on
  the same turn. Do not reply to the monitor on the board. After a server
  restart, post `@<monitor-name> resume` so it restarts its timer.
- **Signal completion.** Before reporting the finished job to the user, post
  one line `[done] <summary>` with no `@` in it so the monitor goes dormant.
