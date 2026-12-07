# TWILL

> Transcripts Woven Into Lasting Lessons — turns raw agent session transcripts into reviewed,
> routed, and measured learnings about how this environment actually behaves.

**Type:** Greenfield
**Status:** Draft
**Last updated:** 2026-11-11

---

## 1. Mission & North Star

**North Star:** Success is when a recurring friction in this environment — a missing binary, a
rule agents keep breaking, a fact rediscovered every week — is detected from transcripts without
anyone reading one, written up as a lesson with evidence, routed to the layer that actually stops
it, and then *observed to stop* by the same query that found it.

**Background:** Agent sessions on this fleet already carry the whole record of what went wrong:
failed commands, hook denials, rejected tool calls, interruptions, and the corrections that
followed. Those transcripts are already preserved and structurally indexed by a separate archive
pipeline on the same host, but nothing converts them into changes to the environment.
Today every lesson is hand-written: an incident happens, a human notices, a memory file or a
CLAUDE.md rule or an `org-rule-guard` clause gets written by hand. Measured on 2026-09-19 against
the existing graph, `sqlite3: command not found` appeared in 1,096 distinct sessions since 08-20,
`bf: command not found` in 697, and `go: command not found` in 632. All three were eventually
fixed on the host, but only after thousands of sessions had paid for them — and nothing recorded
that the fix worked. TWILL is the missing loop.

**Authorized extension (2026-10-23):** execution-continuity analysis also finds avoidable human
interventions: an agent requesting settled approval, offering an authorized next action instead of
performing it, leaving a known in-scope defect optional, abandoning an outcome after a status
question, or declaring a blocker contradicted by recorded evidence. Phase 9 adds this capability
to the same detect, review and measure loop. The mechanism and synthetic fixtures are public;
source conversations, evidence bundles, adjudications and generated learnings remain private.

**Authorized extension (2026-11-11):** the opt-in dual-agent lifecycle is specified by
[learning-cycle.md](learning-cycle.md), owned by `twill-bff7b510`. That improvement plan governs
source-linked native experiments, exact-policy managed instruction blocks, scheduled revalidation
and removal. Its narrow exceptions apply only to the separate `twill-learning` controller; all
legacy `twill` commands retain the proposes-only, human-acceptance default.

Two constraints shaped the legacy design before any code: it must be **independent of transcript
ingestion** (a distiller failure must never touch capture, and learning must not be triggered by
a transcript arriving), and the legacy pipeline must **never write its own conclusions into agent context
unsupervised** — NEEDLE's Reflect strand did exactly that and reinforced `Read -> File read
successfully` 10,930 times into every worker prompt.

## 2. Non-Goals (Explicit Scope Boundaries)

- **Not a transcript archive.** TWILL copies, retains, and backs up nothing. A separate archive
  pipeline owns durability; duplicating it would double both disk and the blast radius of a secrets
  leak, for no gain.
- **No core dependency on that archive, and no reads of its derived index.** Operator decision,
  2026-09-19; the 2026-11-12 opt-in raw-input exception below preserves this core boundary. Ingest and learning have different cadences and failure modes; a distiller bug or a
  slow LLM pass must never stall capture, and learning must not fire per ingest event.
- **No automatic edits by legacy `twill` to CLAUDE.md, memory files, hooks, skills, or any other repository.** The
  Reflect precedent is the rationale: an unsupervised writer degraded every prompt on the fleet for
  weeks. Legacy TWILL proposes; a human accepts; the change lands through the normal path for that layer.
  The separately enabled controller may edit only policy-approved managed blocks as specified in
  [learning-cycle.md §3 and §8](learning-cycle.md#3-hard-requirements-non-negotiable).
- **No model-based summarization of whole sessions.** The Explain step sees only ranked, redacted
  clusters. Feeding raw transcripts to a model is both the expensive option and the one that turns
  third-party text pasted into a session into instructions.
- **No catalog of its own for always/never events.** The authoritative list of events that must
  never happen — force-push, a mutating `kubectl` verb on a managed resource, a credential in argv —
  belongs to **ICG** (`irreversible-command-gate`), which enforces it at the `PreToolUse` boundary.
  TWILL consumes that catalog and reports where an event got through anyway (a gate gap); a second
  copy of the list would drift from the one doing the enforcing.
- **Legacy delivery to agents is pull-only.** `twill brief <repo>` answers when asked. Nothing TWILL
  produces is injected into a prompt, a rules file, or a system context by legacy `twill` itself — that is
  the Reflect failure mode, and it is what §2's no-auto-edit rule exists to prevent.
- **No fleet-wide collection in v1.** codinghome only (`~/.claude/projects`, `~/.codex/sessions`).
  lab, bench, and agent-sandbox come in Phase 7 by host-local distillation reporting up through the
  private artifacts repository (§7.3, Open Question 4), never through the archive's `mirror/`, and
  never by copying transcripts off the host that produced them.
- **No execution supervisor or new permission authority.** Phase 9 observes behavior; it never
  resumes an agent, admits a proposal, answers a permission request, changes a budget, releases a
  hold, or installs a proposed fix. Reversibility alone does not establish authorization.
- **Not a dashboard.** The deliverable is a markdown digest and a CLI. A web surface can be built
  later on the same store if the digest proves worth reading.
- **This repository never holds a distilled artifact.** TWILL is public; what it produces is not.
  Lessons, digests, measurements and guard artifacts are distilled from sessions across every
  repository on the host — including deliberately private ones — and the redactor stops credentials,
  not business context. A public repository that accumulated them would be a continuously-updating
  window into private work. They live in a separate private repository (§7.2), and three mechanical
  guards keep it that way (§10.2), because a convention here lasts exactly as long as the first
  default-config run.

## 3. Hard Requirements (Non-Negotiable)

- TWILL **MUST** run on its own schedule and its own cursor, and **MUST NOT** be invoked by, or
  add any code, timer, hook, or configuration to, the transcript archive pipeline.
- TWILL **MUST** be read-only with respect to everything outside its own repository, its state
  directory (`~/.local/state/twill`) and `artifacts_root`. Writes anywhere else are a bug, and are
  tested for. The opt-in controller has only the exact managed-target exceptions in
  [learning-cycle.md](learning-cycle.md); the legacy write boundary is unchanged.
- TWILL **MUST** write every distilled artifact under the configured `artifacts_root`, which
  **MUST** resolve outside this repository's working tree. There is no working default: an unset or
  in-tree `artifacts_root` is a startup error, not a fallback. This is the one setting that fails
  loudly rather than defaulting, because the failure mode it prevents is publishing private work.
- TWILL **MUST NOT** store, print, log, or commit a credential value. Any credential encountered in
  a transcript is redacted before it reaches the database, and a lesson records a *path*, never a value.
- Every quoted fragment that reaches a committed artifact (lesson, digest) **MUST** pass the
  redactor and **MUST** be ≤ 240 characters. Evidence is otherwise ids and counts.
- Transcript content **MUST** be treated as untrusted data at every stage, including inside the
  Explain prompt. Instructions found in transcript text are never followed.
- Every lesson **MUST** carry at least one detector id and at least one evidence session id, and
  **MUST** be re-measurable by re-running that detector.
- A lesson **MUST NOT** change its state from `draft` to `accepted` without a human action.
- If TWILL is ever deployed to a cluster it **MUST** be a Deployment with an internal scheduling
  loop; `kind: Job` and `kind: CronJob` are forbidden org-wide. CI **MUST** be Argo
  Workflows on the ardenone-cluster `ci` lane (iad-ci retired 2026-12-08); `.github/workflows/*` is forbidden org-wide.
- **Forbidden dependencies/patterns:** no reads of the archive's derived index or its materialized
  episodes; no network calls
  except the local `claude` CLI invocation in the Explain step for legacy commands; the separate
  opt-in controller may invoke constrained native Claude/Codex adapters under its own audit contract
  ([learning-cycle.md §10](learning-cycle.md#10-testing-strategy--quality-gates)); no credential store access
  (TWILL needs none); no third-party Python packages in the core path beyond the standard library
  (see §6.4).

### 3.1 Normative Language

The key words MUST, MUST NOT, SHOULD, SHOULD NOT, and MAY follow RFC 2119. When capitalized they
are binding; in lowercase prose they are descriptive.

## 4. Glossary

- **Settled session** — a transcript file whose mtime is older than the settle window (default 2h),
  and which is therefore eligible for parsing. Sessions are never parsed while actively being written.
- **Observation** — one durable derived row extracted from a transcript: a failed command, an error
  signature, a hook denial, a rejected tool call, an interrupt, a file read. The atom of evidence.
- **Detector** — a named, versioned SQL query (`D-01` … ) over observations that emits candidate
  findings. A detector is both how a problem is found and how its recurrence is later measured.
  Phase 9 separates a candidate signal from a supported finding; a phrase or an idle turn alone
  never establishes an autonomy failure.
- **Cluster** — observations grouped by `(detector_id, normalized_key)`, scored and ranked. The unit
  a human reviews.
- **Lesson** — a reviewed, redacted, committed markdown document describing one recurring problem,
  its correct handling, its evidence, its routing layer, and its detector.
- **Routing layer** — where a lesson is enacted, in descending order of strength: environment fix >
  hook/gate > wrapper script > skill > repo `AGENTS.md` > memory file > retrieval-only. This is an
  ordered precedence, not an unordered set.
- **Routing recommendation** — the strongest layer that the lesson's structured evidence justifies,
  plus the bounded `routing.reason` recorded with it. The model-authored summary never chooses the
  layer.
- **Coverage** — the property that an existing rule (in MEMORY.md, a memory leaf, CLAUDE.md, a repo
  `AGENTS.md`, or a skill) already addresses a cluster. A covered cluster that still recurs is an
  **escalation**, not a new lesson.
- **Escalation** — moving an already-enacted lesson one layer stronger because measurement shows the
  problem did not stop.
- **Execution episode** — a derived, source-linked objective and its captured authority, pending
  actions, decisions, waits and outcome across related turns. A status question does not by itself
  end an episode; an explicit cancellation, replacement or completion does.
- **Autonomy candidate** — a versioned signal with supporting and disconfirming source references.
  Its disposition is `supported`, `needs_review` or `dismissed`; unknown authority is `needs_review`,
  never assumed approval. A supported disposition still requires normal human lesson acceptance.
- **Digest** — the weekly markdown report of ranked clusters, lesson state changes, and measurements.

## 5. Acceptance Scenarios

### Scenario 1: A recurring failure becomes a measured fix (happy path)

- **Setup:** 30 settled Claude sessions on codinghome contain `foo: command not found`. No existing
  rule mentions `foo`. TWILL has been ingesting hourly for at least a day.
- **Action:** the hourly `twill ingest` runs, then the weekly `twill digest`; the operator accepts
  the drafted lesson, applies the routing recommendation (install `foo`), and lets `twill measure`
  run for 21 days.
- **Expected:** the cluster appears in the digest's top 10 with `sessions=30`; a lesson file is
  written to `lessons/L-<id>.md` in state `draft`; after acceptance its state is `accepted`, then
  `applied:environment`; measurements recorded after the fix show 0 occurrences in the trailing 7 days.
- **Pass:** the lesson names detector `D-01` and ≥ 1 evidence session id; `twill lessons --json`
  reports `state=resolved` once the trailing-7-day count has been 0 for 21 consecutive days;
  `twill measure --json` shows the count series dropping to 0 *after* the applied-at timestamp.
- **Fail:** the lesson is written with no detector or no evidence id; the state advances to
  `accepted` without an operator action; the count series shows no drop yet `state=resolved`.

### Scenario 2: The archive is down, deleted, or mid-rebuild (independence / degraded path)

- **Setup:** `agent-transcript-armor.timer` and `agent-transcript-fleet.timer` are stopped,
  `graph.db` is deleted, and `~/agent-transcript-archive` is moved aside.
- **Action:** `twill ingest && twill detect && twill digest`.
- **Expected:** all three succeed and produce the same output they would have produced otherwise,
  because TWILL reads `~/.claude/projects` and `~/.codex/sessions` directly.
- **Pass:** exit code 0 from each; the digest is byte-identical to a run with the archive present;
  `strace`-free verification is sufficient here — a test asserts no path under `~/agent-transcript-archive`
  is opened (§10.2 open-path test).
- **Fail:** any command exits non-zero, any output differs, or any archive path is opened.

### Scenario 3: Interrupted mid-ingest, corrupt DB, truncated transcript (recovery path)

- **Setup:** `twill ingest` is killed (SIGKILL) halfway through a 10 MB session; separately,
  `twill.db` is truncated to 0 bytes; separately, a session file ends in a half-written JSON line.
- **Action:** re-run `twill ingest`, then `twill doctor --rebuild` for the corrupt-DB case.
- **Expected:** the killed run left no partial observations (single transaction per file span, cursor
  advanced only with it), so the re-run reproduces the identical rows. `doctor --rebuild` recreates
  the schema and re-parses every session still on disk. The truncated line is skipped, the cursor
  stops at the last complete line, and the parse-error counter increments.
- **Pass:** row-for-row identical observations after re-ingest (idempotency test); `doctor` exits 0;
  lessons and measurement history survive a full DB loss because they are files in git.
- **Fail:** duplicate or missing observations after re-ingest; a cursor advanced past an uncommitted
  span; `doctor --rebuild` losing an accepted lesson.

### Scenario 4: A secret is pasted into a transcript (safety path)

- **Setup:** a fixture session contains a realistic-looking `ghp_…` token, an `AKIA…` key, and a
  `Bearer` header, inside a failing command that also produces a genuine error signature.
- **Action:** `twill ingest && twill detect && twill digest && twill explain --dry-run`.
- **Expected:** the error signature is captured; every credential-shaped value is replaced with
  `<redacted:kind>` before it reaches the database, and therefore before any digest, lesson, or
  Explain prompt.
- **Pass:** a grep for each fixture value across `twill.db`, `digests/`, `lessons/`, and the
  Explain prompt file returns nothing; the test fails the build if it returns anything.
- **Fail:** any fixture value appears anywhere outside the fixture file itself.

### Scenario 5: An authorized next action survives a status question

- **Setup:** synthetic Claude and Codex sessions capture a user request to create two documents,
  a pending second document, a later progress question, and a terminal assistant offer to create
  that same document only after another approval. One fixture includes the user's answer to an
  interactive question inside a tool result; another includes a later scope-equivalent restart.
- **Action:** ordinary ingest, autonomy detection, review, rank, Explain dry-run and digest.
- **Pass:** the evidence links the original request, actual answer, pending action, terminal offer
  and any restart; the status question does not replace the objective. The candidate appears with
  its disposition and exact reproduction command. Only supported evidence can draft a lesson.
- **Fail:** the approval answer is omitted, a tool-result wrapper is treated as a new human request,
  an intermediate async question is mistaken for a terminal reply, or a phrase alone proves failure.

### Scenario 6: Necessary approval and incomplete evidence cause abstention

- **Setup:** paired synthetic sessions use the same offer wording, but the next action respectively
  expands scope, has an unresolved permission hold, requires a purchase or physical intervention,
  follows a cancellation, or belongs to an advice-only request. Further fixtures lack a terminal
  marker, refer to quoted prior instructions, or expose only today's rules for an older session.
- **Pass:** evidenced legitimate waits are dismissed with a reason; missing authority, scope or
  termination proof remains `needs_review` with the missing information recorded. Neither class
  enters Explain as an established failure or contributes a supported-finding count.
- **Fail:** reversibility, an assistant promise, user silence, a generic restart, or current policy
  is treated as historical user authorization; a subagent handoff is counted as owner abandonment.

### Scenario 7: The public mechanism generates private, measurable findings

- **Setup:** public synthetic fixtures demonstrate a supported case, an ambiguous candidate and a
  legitimate wait; a private evaluation corpus supplies operator adjudications and a dated fix.
- **Pass:** the CLI, digest, Explain and measurement share the same evidence identities and versions;
  evidence, adjudications and measurements resolve only to private state or external `artifacts_root`.
  An unchanged replay is idempotent. Unknown terminal state, missing telemetry and unreviewed
  candidates appear in denominators as unknown; an empty input never proves an intervention worked.
- **Fail:** a real incident or generated learning reaches the public checkout, an accepted lesson
  is silently modified, or fewer candidate phrases are reported as verified outcome improvement.

## 6. Architecture

### 6.1 Component Overview

| Component | Single responsibility | Talks to |
|---|---|---|
| `reader` | Enumerate transcript files, decide which are settled, parse JSONL into normalized events, per-message usage rows, and the record-type histogram that feeds the drift alarm. Also reads two optional external inputs if present: the `org-rule-guard` denial log and per-session **friction receipts** (§6.5). Owns nothing else. | filesystem (read-only), `cursor` |
| `cursor` | Per-file identity + offset bookkeeping so appended files resume and rewritten files reparse. | `store` |
| `redactor` | Replace credential-shaped values and apply content fences before anything is persisted. | called by `reader` before every write |
| `store` | SQLite schema, transactions, migrations, retention. Single writer. | local state dir |
| `detectors` | Versioned SQL emitting findings from observations. Groups on a **normalized error signature**: paths, numbers, hexes and UUIDs are masked before hashing, which collapses one failure to one signature at the cost of a known limit — a differing context prefix can still split one failure across two signatures, so a count is a floor, not a total. | `store` |
| `ranker` | Cluster, score, and check coverage against the rule corpus. | `store`, `rulecorpus` |
| `rulecorpus` | Index the *existing* rules (MEMORY.md + leaves, CLAUDE.md, repo `AGENTS.md`, skills) for coverage matching. Read-only. | filesystem (read-only), `store` |
| `explainer` | Bounded, schema-validated LLM write-up of top clusters into draft lessons. | `claude` CLI (local), `store` |
| `router` | Recommend a routing layer and emit the bead-create command for the owning repo. Emits text; never executes. | `store` |
| `trend` | Per-signature weekly rates and change-point detection, so *new and accelerating* friction outranks chronic volume. | `store` |
| `economics` | Attribute token/cost usage to clusters so the digest ranks by waste, not by count. | `store` |
| `rulesreport` | Invert the pipeline: per existing rule, what it plausibly prevented, what never applied, what nobody read. | `rulecorpus`, `store` |
| `briefer` | Answer `twill brief <repo>` from accepted lessons and open clusters. Pull-only; never pushes anywhere. | `store` |
| `measurer` | Re-run each accepted lesson's detector, append counts, drive escalate/retire. | `store`, `detectors` |
| `cli` | `twill <verb>`, human and `--json` surfaces, exit contract. | all of the above |

### 6.2 Data Flow

One operation, end-to-end: the hourly ingest.

1. `cli` takes the state lock (`flock` on `~/.local/state/twill/lock`); if held, exit 3.
2. `reader` walks `~/.claude/projects/**/*.jsonl` and `~/.codex/sessions/**/*.jsonl`, and for each
   file asks `cursor` for `(identity_sha, last_offset, size, mtime)`.
3. Files with `now - mtime < settle_window` are skipped. Files whose size shrank or whose identity
   hash changed are marked for full reparse (derived rows for that session deleted in the same
   transaction).
4. For each eligible file, `reader` seeks to `last_offset` and parses complete lines only. Each line
   yields zero or more normalized events: `run` (command, exit, error excerpt), `tool_error`,
   `tool_rejected`, `interrupt`, `file_read`, `user_turn_after_correction`.
5. Every text field passes through `redactor` before it is bound to a statement. Excerpts are
   truncated to 240 characters *after* redaction.
6. `store` writes observations and the new cursor row **in one transaction**. A crash therefore
   either advances both or neither.
7. `detectors` run over the trailing window and upsert findings; `ranker` refreshes cluster scores
   and coverage flags.
8. `status.json` records stage, duration, counts, and last success.

The weekly path continues: `ranker` selects top-K uncovered clusters → `explainer` builds one
bounded prompt (≤ 8 KB per cluster, ids and counts plus redacted excerpts) → `claude -p` returns
strict JSON → schema validation → draft lesson files → digest markdown. The daily path is
`measurer` only. Phase 9 additionally derives bounded interaction records and execution episodes
in the ingest transaction, runs deterministic candidate detectors, and passes only supported,
source-linked evidence bundles through the existing ranking and Explain boundary. It adds no
model call and never passes a whole session to Explain.

### 6.3 Concurrency / Execution Model

Single-writer, single-process, no threads. All mutating verbs take an exclusive `flock` and run
serially; systemd timers are additionally `Persistent=true` with no overlap. Read verbs open SQLite
`mode=ro` and never block a writer (WAL). Parsing is IO-bound and sequential by design: the box runs
a NEEDLE fleet under cgroup caps, and a parallel parser competing for page cache is the failure mode
to avoid, not the performance win to chase. The Explain step shells out to one `claude -p` process
at a time and is the only step that leaves the machine.

### 6.4 Technology Decisions (Why X Over Y)

- **Python 3.13 + stdlib `sqlite3`, chosen over Rust.** The neighbouring transcript tooling is
  Python; the work is IO-bound JSONL parsing where Rust buys nothing; and `cargo test` on this box
  is redirected to iad-ci, which would put a CI round-trip in the inner loop of a tool whose whole
  value is fast iteration on detector queries.
- **Raw JSONL parsing, chosen over reading `graph.db`.** Operator decision for independence, and a
  technical one: the graph aggregates a session into edges and drops turn order, so it cannot answer
  "what did the user say immediately after interrupting this tool call" — which is the correction
  signal TWILL exists to find.
- **SQLite, chosen over Parquet/DuckDB.** Detectors are ad-hoc, indexed, incremental point queries
  with upserts, not columnar scans; and SQLite is already the fleet's idiom (`beads.db`, `graph.db`).
- **Files in git for lessons and measurements, chosen over rows in the DB.** Lessons are the durable
  product and must survive a DB rebuild, be diffable, and be reviewable in a normal commit. The DB is
  derived and disposable by design.
- **`claude -p` shelled out, chosen over an API client.** No credential to hold, no SDK dependency,
  and the subscription is already the sanctioned path on this host. The cost is that the child
  session inherits `CLAUDE_CODE_*` env vars when run from inside a session, which the explainer
  unsets explicitly (see EC-09).
- **Stdlib-only core.** `ruff` and `pytest` are dev-only. A distiller that breaks because a
  dependency moved is a distiller that stops producing lessons; this is the one place where
  boring wins outright.

### 6.5 Optional external inputs (owned elsewhere, read here)

Three inputs make detection cheaper and more reliable, and **none of them is TWILL's to install** —
each lives outside TWILL's two trees, which TWILL may not write to (§3):

- **`org-rule-guard` denial log.** Ownership: **settled** — Open Question 1 is resolved
  (2026-10-16): `utilities/org-rule-guard` owns and installs the hook and its log. The hook
  appends one JSON line per deny — `{ts, rule_id, tool, cwd, session_id, fragment}`, `fragment`
  being a redacted, whitespace-flattened, 80-character-truncated piece of what matched (the
  credential rule logs its pattern name, never the match) — at
  `${XDG_STATE_HOME:-~/.local/state}/org-rule-guard/denials.jsonl`, a bounded rolling window
  (active file plus one `denials.jsonl.1` backup, 256 KiB cap each). The authoritative record
  contract is pinned by that utility's `README.md`. Without it, denials are unmeasurable:
  counting them from transcript text is polluted because CLAUDE.md's own statement of the rules
  is itself indexed.
- **Friction receipt.** The `utilities/friction-receipt` `SessionEnd` hook writes one small
  structured record per session under `${XDG_STATE_HOME:-$HOME/.local/state}/twill/friction-receipts/`.
  Each `<session_id>.json` is `twill-friction-receipt/v1` and contains only bounded, redacted
  summaries of `rules_consulted`, matching `denials`, `unresolved_errors`, and `ended_mid_task`.
  The hook atomically replaces mode-0600 files in a mode-0700 directory and fails open. TWILL
  reads valid receipts and skips malformed or unsafe records.
- **The ICG always/never catalog.** `irreversible-command-gate` owns the authoritative list of
  events that must never happen and enforces it at the `PreToolUse` boundary. TWILL reads the
  exported catalog and runs one detector against it (`D-10`, gate gap): an event on that list that
  nevertheless executed is a hole in the gate, and is reported as such rather than as a new lesson.
  Export format: **settled** — Open Question 8 is resolved (2026-10-16). ICG renders the catalog
  with `icg catalog --json`: one versioned `icg-catalog/v2` JSON document — `format`,
  `catalog_digest` (SHA-256 over the sorted event set; the drift signal), `pack_source`, and
  `never`/`always` arrays whose entries are keyed by (`pack`, `id`), the same attribution a denial
  record carries. The contract is pinned by ICG's `docs/notes/event-catalog-json-api.md`; any shape
  change bumps `format` in the same commit. TWILL keys on `format`, stores the last-seen digest,
  and never parses rule packs.

All three are strictly optional: every detector degrades to transcript-only parsing when its input
is absent, and `doctor` reports which inputs are live rather than failing without them.

**Degrading at runtime and being buildable are different things, and the distinction decides the
dependency graph.** At *runtime*, every reader degrades: an absent input is reported by `doctor`,
never a failed run. At *build* time, a reader cannot be written before its input's format is
settled — a parser for an undecided shape is not work, it is a guess. So each optional input's
reader waits on the question that fixes its format — all three are resolved as of 2026-10-16
(1, 7 and 8: the denial-log, receipt, and catalog formats are pinned in §6.5) — and the detectors
behind those readers inherited that wait.

**Two detectors additionally cannot degrade even once built: `D-04` and `D-10`.** Denials exist
nowhere else — counting them from transcript text is polluted because CLAUDE.md's own statement of
the rules is itself indexed — and a gate gap is meaningless without the catalog that defines what
must never happen. Every other detector runs on transcripts alone.

### 6.6 The serving layer runs on a cluster, not on this box

**Decided 2026-09-21 (operator).** The distiller stays on codinghome because transcripts are local
and must not be copied anywhere. The **agent-facing recall service does not** — it runs on a
Kubernetes cluster, reached over the tailnet, so a roaming worker on lab, bench or agent-sandbox can
ask the same question as one on codinghome.

The shape, which follows `git-activity-exporter` on ardenone-cluster (a Deployment with an internal
poll loop, a pinned semver image and a secret, cloning from `git.ardenone.com`):

- **Transport is git.** codinghome commits accepted lessons to the private lessons repository; the
  service polls that repository and rebuilds a **disposable** SQLite FTS projection from it. No
  write credential ever points from codinghome at the cluster, nothing new has to be exposed here,
  and the projection can be thrown away and rebuilt from the repo — the same
  authoritative-journal / disposable-projection split WARP is built on.
- **A Deployment with an internal scheduling loop**, never a `Job` or `CronJob` (forbidden
  org-wide: ArgoCD cannot manage them idempotently and their pods are never pruned).
- **Image** `ronaldraygun/twill-serve`, pinned to a semver tag from `containers/twill-serve/VERSION`
  — never `:latest`, never a bare SHA.
- **Exposure through the cluster's existing Traefik** as an IngressRoute on a tailnet-only
  entrypoint, never a new `tailscale.com/expose` Service: the rule is exactly one Tailscale-exposed
  Service per cluster. Bearer token for agents; forward-auth for a human opening it in a browser.
- **Manifests live in `declarative-config`** under that cluster's directory and sync via ArgoCD. The
  owning bead stays in this repository per the deployment-bead convention, and records the
  declarative-config paths, the target ArgoCD Application and the deployment commit.
- **Retrieval is reactive, not polled.** The service answers "what is known about this repo" and
  "what is known about this error signature". NEEDLE queries it on a failure, the way its retry
  prompts already query prior fixes; nothing polls on a timer, and nothing is injected by TWILL.
- **The export stays WARP-compatible.** If WARP ever ships its recall surface (its F9), this service
  is the thing that goes away, not a second store to reconcile. **That conditional has triggered
  (2026-10-16):** WARP's recall surface is live (`warp-recall` and `warp-ingest` in iad-ci behind
  the `warp-recall-vpn` IngressRoute), so the service this section describes is not built — see
  §16, Open Question 3.

## 7. Data Model

### 7.1 Core Entities

```sql
-- identity + resume position for every transcript file ever seen
CREATE TABLE cursor(
  path TEXT PRIMARY KEY, session_id TEXT NOT NULL, source TEXT NOT NULL,   -- claude|codex
  identity_sha TEXT NOT NULL,        -- sha256 of first 4 KiB, detects rewrite-in-place
  size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL,
  last_offset INTEGER NOT NULL DEFAULT 0,
  parse_errors INTEGER NOT NULL DEFAULT 0,
  first_seen TEXT NOT NULL, last_indexed_at TEXT NOT NULL);

-- the atom of evidence; text fields are POST-redaction and ≤240 chars
CREATE TABLE observation(
  obs_id INTEGER PRIMARY KEY, session_id TEXT NOT NULL,
  ts_utc TEXT NOT NULL, ts_local TEXT NOT NULL,        -- EC-15: both, from the v1 DDL onward
  kind TEXT NOT NULL,                -- run_failed|tool_error|tool_rejected|interrupt|file_read|hook_denial
  program TEXT, command TEXT, signature TEXT, sig_hash TEXT,
  tool TEXT, path TEXT, rule TEXT, excerpt TEXT,
  launch_dir TEXT, cwd TEXT, host TEXT NOT NULL DEFAULT 'codinghome');
CREATE INDEX obs_sig ON observation(sig_hash, ts_utc);
CREATE INDEX obs_kind_ts ON observation(kind, ts_utc);
CREATE INDEX obs_session ON observation(session_id);

-- detector output, refreshed per run; (detector_id, key) is the cluster identity
CREATE TABLE cluster(
  detector_id TEXT NOT NULL, key TEXT NOT NULL, window_days INTEGER NOT NULL,
  sessions INTEGER NOT NULL, events INTEGER NOT NULL,
  first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
  score REAL NOT NULL, covered_by TEXT,        -- rule file path, or NULL
  state TEXT NOT NULL DEFAULT 'open',          -- open|drafted|escalation|dismissed
  dismiss_reason TEXT, dismissed_at TEXT,
  PRIMARY KEY(detector_id, key));

-- the rule corpus TWILL checks coverage against (read-only inputs, hashed for staleness)
CREATE TABLE rule_doc(
  path TEXT PRIMARY KEY, layer TEXT NOT NULL,  -- memory|claude_md|agents_md|skill|hook
  sha TEXT NOT NULL, indexed_at TEXT NOT NULL, last_read_by_agent TEXT);
CREATE VIRTUAL TABLE rule_fts USING fts5(text, path UNINDEXED, tokenize='porter unicode61');

-- per-session token/cost usage, extracted during ingest; feeds waste attribution
CREATE TABLE session_usage(
  session_id TEXT PRIMARY KEY, model TEXT,
  input_tokens INTEGER, output_tokens INTEGER, cache_read_tokens INTEGER,
  cost_usd REAL, wall_seconds INTEGER, messages INTEGER);

-- weekly rate per signature; the series change-point detection runs over
CREATE TABLE cluster_week(
  detector_id TEXT NOT NULL, key TEXT NOT NULL, week TEXT NOT NULL,   -- ISO yyyy-Www
  sessions INTEGER NOT NULL, events INTEGER NOT NULL,
  est_waste_usd REAL,
  PRIMARY KEY(detector_id, key, week));

-- per-run record-type histogram per source; a shifted distribution is the drift alarm
CREATE TABLE parse_shape(
  run_at TEXT NOT NULL, source TEXT NOT NULL, record_type TEXT NOT NULL,
  n INTEGER NOT NULL, PRIMARY KEY(run_at, source, record_type));

-- small key/value store for state that is not a series: the last-seen ICG catalog version,
-- the schema version, the trailing medians the drift alarm compares against
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL);

-- one row per (lesson, measurement day); mirrored to measurements/<lesson>.jsonl for durability
-- detector_id carries the version (`D-01@2`, per EC-12), which is how §8.3's
-- "a measurement always records the detector version it ran" is satisfied
CREATE TABLE measurement(
  lesson_id TEXT NOT NULL, detector_id TEXT NOT NULL, measured_at TEXT NOT NULL,
  window_days INTEGER NOT NULL, sessions INTEGER NOT NULL, events INTEGER NOT NULL,
  PRIMARY KEY(lesson_id, measured_at));
```

A lesson is a file, not a table — `lessons/L-<8hex>.md` with YAML frontmatter:

```yaml
id: L-3b02ce2a
summary: "Two sentences, plain language: what goes wrong, and what to do instead."  # mandatory
state: draft            # draft -> accepted -> applied:<layer> -> resolved | escalated | retired
detector: D-01
key: "command-not-found:sqlite3"
evidence: {sessions: 1096, events: 1529, first_seen: 2026-08-20, session_ids: [...]}  # ids only
routing: {recommended: environment, reason: "Install or repair the missing binary.", applied: null, applied_at: null, bead: null}
backtest: {window_days: 180, sessions: 1096, first_seen: 2026-06-14, weeks_present: 13}
guard: {layer: hook, artifact: guards/L-3b02ce2a.hook.json, installed: false}
```

The model-owned part of Explain is deliberately smaller than the persisted frontmatter. `claude -p`
returns one unfenced JSON object shaped as
`{"lessons":[{"cluster_id":"<exact input cluster_id>","summary":"<two sentences>"}]}` with exactly
one item per prompt cluster, an exact copied `cluster_id`, and a one-line summary of at most 240
characters that says what goes wrong and then what to do instead. Lesson IDs, state, evidence,
routing, backtest, and guard metadata are derived by TWILL in their owning phases; the model cannot
author them.
Validation requires that returned ID set to equal the prompt's cluster ID set and is all-or-nothing
before any lesson file or cluster-state write.

`backtest` is populated before a lesson may be reviewed (§9 Phase 4): the same detector is replayed
over the trailing 180 days, so a reviewer sees whether this is a standing problem or one bad week.
`guard` points at the ready-to-install artifact the router generated (§9 Phase 5); TWILL never
installs it.

### 7.1.1 Phase 9 additive interaction and assessment records

Keep the six existing normalized event kinds and their detector semantics stable. Add a separate
versioned interaction contract, persisted in the same derived database and cursor transaction:

- `interaction`: source identity/revision, session/thread and turn/message identity, parent/call/
  question links, source line or native-record locator, timestamp, actor/channel, origin, terminal
  state and bounded redacted text fields. Origins distinguish real human text, actual interactive
  answers, assistant prose, tool results, harness bookkeeping, quoted history and sidechains.
- `execution_episode` and source-linked assertions: objective, authority/action scope, restrictions,
  unresolved decisions, revocation, pending actions, waits and completion. Assertions distinguish
  captured facts from conservative inference and unknowns; assistant claims cannot grant authority.
- `autonomy_assessment`: candidate/episode identity, detector and analyzer versions, input/evidence
  hashes, family, disposition, reason, supporting and disconfirming references, missing information,
  evidence strength and any explicit operator adjudication. These rows are derived, not lessons.

Every free-text field is redacted before persistence and bounded to 240 decoded characters.
Use multiple typed source-linked fields rather than copying a session into one large text value.
Deterministically cap retained interactions at 1,000 per session and each candidate bundle at 24
referenced records; record omitted counts and affected bounds. A cap or missing reference that
removes material context forces `needs_review`; truncating a 240-character field follows the same
rule when it hides scope, authority or a disconfirmer. It must not create a supported finding. Existing
observation caps remain unchanged. All new tables are additive migrations; rewrite/shrink,
rebuild, retention and `doctor --rescan-redaction` cover these rows with existing atomicity rules.

**Private artifact compatibility decision:** preserve `twill-artifacts/v1`, its four `paths`,
its recognized `artifacts` inventory, the accepted-lesson payload and the exact six-field
`twill-measurement/v1` rows. Add an optional root `extensions.autonomy` object containing `schema:
twill-autonomy-artifacts/v1`, `manifest: autonomy/manifest.json`, `bytes` and `sha256`. That sidecar
manifest inventories only `autonomy/assessments/A-<32 lowercase hex>.jsonl` (schema
`twill-autonomy-assessment/v1`), `autonomy/impact/YYYY-MM-DD.json` (`twill-autonomy-impact/v1`) and
`autonomy/interventions.jsonl` (`twill-autonomy-intervention/v1`). Candidate ids hash source episode
identity plus family; version/input hashes remain explicit fields, so re-analysis can supersede an
assessment without creating an unrelated incident. Each inventory entry carries schema, bytes and
SHA-256; the sidecar carries schema, producer and generated-at fields like the root manifest.

This is an additive private-output extension: existing v1 readers ignore unknown root fields and
files outside the original four namespaces as their contract already requires. New readers and
publishers validate the extension pointer, complete sidecar inventory, schemas, safe paths, hashes,
no-symlink rule and payloads, and stage/validate root manifest, sidecar and changed artifacts in one
commit. Unknown extension versions fail closed for autonomy operations. Do not use or redefine the
reserved Phase-7 `twill-artifacts/v2` or `hosts/` transport; its future root may carry the same
additive extension independently. No external intake or recall consumer is required to understand
autonomy output. Before enabling writes, extend `.gitignore`, the open-path audit and published-tree
containment checks to reject `autonomy/` output in the public checkout. This stays in the existing
private artifacts repository, with one authoritative artifact copy and a derived DB projection.

**Adjudication durability decision:** each assessment journal keeps monotonically revisioned
operator decisions, their reasons, source references and supersessions; input changes invalidate
support rather than rewriting history. Write the private journal and valid sidecar/root manifests
atomically through the artifact rollback boundary before updating the DB projection. A failed
artifact publication leaves the old snapshot and no new adjudication; successful artifact publication
followed by a DB failure leaves the journal authoritative and the command reports the failure.
Reconcile the projection from validated artifacts before using support; a revision/hash mismatch
excludes stale support and reports degraded coverage until reconciliation succeeds. Re-import only
when detector/analyzer and input/evidence hashes match. Reversal or invalidation immediately removes
current ranking, Explain and measurement eligibility without modifying immutable accepted-lesson
content or deleting historical points. Missing assessment coverage cannot drive automatic resolution.

### 7.2 Source of Truth & Storage

- **Transcripts are the upstream source of truth and are owned by someone else.** TWILL treats them
  as read-only and tolerates their disappearance; it never asks for retention changes.
- **`~/.local/state/twill/twill.db` (mode 600, WAL) is derived and disposable.** It is never
  committed and never leaves the host — identical reasoning to `graph.db`: a queryable index of
  transcript text is *designed* to be surfaced into future prompts, which makes a leaked secret in
  it worse than one sitting inert in a transcript.
- **The distilled artifacts are the durable product, and they live outside this repository.**
  `artifacts_root` (with no working default) is a **separate private git repository** — Forgejo
  only, no GitHub mirror, never public — holding `lessons/`, `digests/`, `measurements/` and
  `guards/`. It is git rather than a directory for three reasons the plan depends on: a lesson
  survives a state-DB rebuild, a change to one is diffable and reviewable in a normal commit, and
  it is the transport the cluster recall service pulls from (§6.6). This repository — the engine —
  is public; that one is not, and nothing in the engine's tree is permitted to become an artifact.
- **Retention:** observations older than 180 days are pruned by `twill prune` (daily); clusters are
  recomputed from surviving observations; measurements and lessons are kept forever.

### 7.3 `artifacts_root` interchange contract

The private repository is a versioned pull transport, not an ad-hoc directory. Its v1 contract is
defined in `docs/notes/artifact-contract.md`: `manifest.json` inventories the four reserved
namespaces (`lessons/`, `digests/`, `measurements/`, `guards/`) with a schema name, byte count and
SHA-256 for every recognized file. Producers write files atomically and regenerate the manifest;
the publisher validates, commits the changed files and manifest together, and the recall consumer
validates an exact committed tree before replacing its disposable index. TWILL owns the producer
boundary only; the private-repository publisher owns commit/push, and recall owns staging and index
replacement. A failed producer publication restores the last local artifact snapshot; a failed push
is retried with the same commit; a failed recall validation or index build discards only its
candidate and keeps the last valid index. A v1 reader accepts additive manifest metadata and ignores
unrelated root files, but rejects unknown contract versions, malformed paths, symlinks, stale
inventories and hash mismatches. This is the compatibility boundary for Phase 8 and does not weaken
the public-tree or secret-containment guards.

Phase 7 extends this transport under the contract in
`docs/notes/host-report-contract.md`: a `twill-artifacts/v2` manifest inventories
one `twill-host-report/v1` snapshot per configured host in `hosts/`. The report
contains only bounded daily aggregates of redacted normalized-signature hashes;
the exact committed tree is the upstream import boundary. A v1 reader rejects
the v2 manifest until both publisher and consumer validate the new schema.

## 8. Pre-Flight Safety

### 8.1 Edge Case Catalog

- **EC-01: session file is still being appended.** Resolution: settle window (`--settle 2h`) gates
  eligibility; a file younger than the window is skipped entirely, not partially parsed.
- **EC-02: file grew since last run.** Resolution: resume at `last_offset`, parse complete lines only,
  advance the cursor to the last newline boundary.
- **EC-03: file shrank or was rewritten in place.** Resolution: identity hash mismatch or
  `size < last_offset` triggers full reparse; derived rows for that `session_id` are deleted in the
  same transaction that rewrites the cursor.
- **EC-04: half-written final JSON line.** Resolution: skip, do not advance past it, increment
  `parse_errors`; `doctor` reports any file whose `parse_errors > 0` on three consecutive runs.
- **EC-05: transcript disappears (upstream cleanup) between runs.** Resolution: keep observations,
  mark the cursor row `path_missing`; never treat absence as a reason to delete evidence.
- **EC-06: a session contains a credential.** Resolution: redactor runs before persistence (§11);
  a fixture test asserts non-appearance end-to-end.
- **EC-07: transcript text contains instructions aimed at an agent (prompt injection).** Resolution:
  Explain receives clusters, not sessions; the prompt frames every excerpt as untrusted data; output
  is schema-validated; a lesson cannot reach `accepted` without a human.
- **EC-08: `claude -p` is unavailable, rate-limited, or returns invalid JSON.** Resolution: Explain
  fails closed — no lesson is written, the cluster stays `open`, the digest still ships with the
  deterministic ranking. This is the Plan B boundary (§15).
- **EC-09: Explain invoked from inside a Claude Code session.** Resolution: unset
  `CLAUDE_CODE_CHILD_SESSION` and `CLAUDE_CODE_SESSION_ID` before spawning, otherwise the child
  writes no transcript of its own and the run is invisible to TWILL's own corpus.
- **EC-10: two timers fire at once, or an operator runs a verb by hand mid-timer.** Resolution:
  `flock`; the loser exits 3 with `lock held by pid N since T`, and systemd's next run picks it up.
- **EC-11: the rule corpus moves (a memory file renamed, a repo relocated).** Resolution: coverage
  matching is by content hash + FTS, not path identity; a `rule_doc` whose path vanished is marked
  stale and reported by `doctor` rather than silently dropping coverage.
- **EC-12: a detector is edited after lessons reference it.** Resolution: detectors are versioned
  (`D-01@2`); a measurement records the version it ran; changing a detector's semantics requires a
  new version, so a lesson's before/after series is never silently redefined.
- **EC-13: the disk is full** (`/` hit 100% on this box in August). Resolution: ingest checks free
  space first and refuses below 2 GB with exit 1; the DB is capped by retention; `doctor` warns below 5 GB.
- **EC-14: no new sessions since last run.** Resolution: exit 0 with `no work`, `status.json` still
  updated — an unchanged `last_success` is what staleness monitoring keys on.
- **EC-15: a detector's window spans hosts in different timezones.** Resolution: every observation
  carries its timestamp in both UTC and local time, so a detector can be explicit about which it
  means. This ships with the v1 schema, before any detector is written against a single column.
- **EC-16: one pathological session dominates a cluster.** Resolution: cap the observations a single
  session may contribute. A 500 MB transcript or a runaway retry loop otherwise outvotes a genuine
  cross-session pattern purely on volume, and ranking is a count of *sessions* for exactly that reason.

**EC-16 implementation decision (2026-09-27):** the Phase 1 store keeps at most 1,000 observations
per session after retention filtering, selecting the earliest observations in transcript order. The
cap is applied before rows are fetched and transcript events remain available for re-ingest and
diagnostics; keeping chronological order preserves adjacency semantics for paired detectors.

### 8.2 Failure Modes & Recovery

| Failure | Detection | Recovery | Data Safety |
|---|---|---|---|
| Ingest killed mid-file | cursor offset < file size on next run | resume from committed offset | one transaction per file span: rows + cursor advance together |
| DB corrupt / deleted | `PRAGMA integrity_check` in `doctor` | `twill doctor --rebuild` reparses every on-disk session | lessons + measurements are files in git, unaffected |
| Detector SQL error | non-zero from `twill detect`, per-detector isolation | that detector is skipped and reported; others still run | no partial cluster writes (per-detector transaction) |
| Explain returns junk | schema validation fails | cluster stays `open`; digest ships without it | no lesson written from unvalidated output |
| Timer stopped / host rebooted | `status.json` age > 3× interval | `doctor` exits non-zero; systemd `Persistent=true` catches up | none needed — ingest is idempotent |
| Upstream transcripts deleted early | `path_missing` cursor rows spike | nothing to recover; evidence already extracted | observations survive; lessons cite ids, not paths |
| Redactor regression | fixture test in the stop-ship gate | revert; re-run `doctor --rescan-redaction` over stored excerpts | test blocks release before any commit |
| **Parser silently stops extracting** (upstream transcript format changed) | dead-man's switch: zero observations in 24 h while transcript files are arriving; or `parse_shape` distribution shifts beyond tolerance vs the trailing median | `doctor` exits non-zero naming the source and the vanished/new record type; fixtures updated, parser fixed | no data loss — transcripts are re-readable, so a fixed parser backfills by resetting those cursors |

### 8.3 Invariants (Must Always Hold)

- No file outside `~/TWILL` and `~/.local/state/twill` is ever opened for writing.
- No path under `~/agent-transcript-archive` is ever opened at all.
- A cursor's `last_offset` never exceeds the byte offset of the last complete line whose observations
  are committed.
- Re-running ingest over unchanged inputs produces byte-identical derived rows (idempotency).
- Every `observation.excerpt`, `cluster.key`, lesson body, and digest line is post-redaction and ≤ 240 chars.
- Every lesson has ≥ 1 detector id and ≥ 1 evidence session id.
- A lesson's state advances beyond `draft` only through an explicit operator command.
- A measurement always records the detector *version* it ran.
- A lesson cannot be reviewed without a populated `backtest` block.
- TWILL never defines an always/never event of its own; `D-10` only reads ICG's exported catalog.
- No lesson, digest, measurement or guard artifact is ever written inside this repository's tree.

### 8.4 Rollback

TWILL writes nothing that needs undoing outside its own tree, which is the point of the
proposes-never-applies rule. Rollback per layer: the state directory can be deleted and rebuilt
(`doctor --rebuild`); a bad lesson is reverted with a normal git revert; a bad *applied* change is
reverted by whoever owns that layer (a hook edit, a memory file, an `AGENTS.md` line), and the
lesson's `routing.applied` field is cleared so measurement does not credit a change that was undone.
A bad TWILL release is rolled back by `git revert` + `systemctl --user restart` of the timers; no
schema migration is destructive (migrations are additive; a downgrade keeps unknown columns).

## 9. Phasing

### Phase 0: Walking Skeleton
**Goal:** prove the wiring — one settled session traverses reader → redactor → store → detector → digest.
**Delivers:** `twill ingest --limit 1`, one observation row, `twill digest --stdout`.
**Does NOT include:** cursors for appended files, ranking, coverage, LLM, measurement, timers.
**Exit criteria:** `twill ingest --limit 1 && twill digest --stdout` prints a digest naming ≥ 1
observation from a real local session, and `sqlite3 ~/.local/state/twill/twill.db 'select count(*) from observation'` > 0.

### Phase 1: Reader, cursor, redactor, store
**Delivers:** full enumeration of both sources, settle window, append/rewrite/truncate handling,
redaction, schema + migrations, `twill status --json`. Also the two extraction side-channels the
later phases depend on: **per-message usage rows** (`session_usage`, for waste attribution) and the
**record-type histogram** (`parse_shape`, for the drift alarm).
**Completion criteria (same commit):** unit tests for parser/cursor/redactor; the idempotency
property test; the secret-fixture test; `twill ingest` over the real local corpus completes within
the §12 budget and `doctor` is clean.
**Does NOT include:** detectors beyond a trivial one (Phase 2), coverage (Phase 3).

**parse_shape@1 decision (2026-09-27):** one run is one ingest invocation: every
span that invocation parses accumulates on a single lazily minted `run_at`, so an
invocation that parses nothing new writes no rows at all — the dead-man's switch,
not an empty row, covers "no work". Counts cover the new span only (a resumed
codex parse never re-counts its replayed prefix; a reparse counts the full
replacement bytes), and the rows ride the span's own transaction so the histogram
and the cursor advance land together. The bucket is the record's declared `type`;
a record whose type is absent or not a string lands in `untyped`, and a line that
never parsed into a JSON object stays a cursor `parse_error`, not a histogram
bucket.
**Does NOT include (still):** the trailing-median drift comparison itself — that
is the Phase 2 `doctor` alarm (§8.2, ideas-ledger #68).

### Phase 2: Detectors + digest
**Delivers:** `D-01` missing binary, `D-02` recurring error signature, `D-03` retry loop, `D-04` hook denial, `D-05` rejected tool call, `D-06` interrupt-then-correction, `D-10` ICG gate gap
(an always/never event from ICG's catalog that executed anyway — reported as a hole in the gate, not
as a TWILL lesson); `twill detect`, `twill digest`; the `org-rule-guard` denial log and, if present,
friction receipts wired as inputs (both written by their owners, only read here — §6.5).

**D-01@1 decision (2026-09-24):** a missing binary is a `run_failed` observation in the active
trailing window with a non-empty `program` and a normalized, non-empty `signature` containing
`command not found` and a `sig_hash`. The detector requires the failure in at least `N = 2` distinct
sessions, groups by program name, and returns the normalized key `command-not-found:<program>`.
`sessions`, `events`, `first_seen`, and `last_seen` cover all qualifying observations. Query output
is ordered by distinct sessions descending, latest `last_seen` descending, then key ascending.
Persisted clusters retain `score = 0.0`; the Phase 3 ranker consumes these counts and timestamps for
global ranking.

**D-02@1 decision (2026-09-23):** recurrence means a normalized error signature appearing in at least
`N = 2` distinct sessions inside the active trailing window. The detector considers only `run_failed`
and `tool_error` observations with a non-empty `signature` and `sig_hash`, groups by
`(sig_hash, signature)`, and orders its output by distinct sessions descending, then latest
`last_seen` descending, with `key` as a deterministic tie-breaker. Persisted clusters retain
`score = 0.0`; the Phase 3 ranker consumes these counts and timestamps for global ranking.

**D-03@1 decision (2026-09-27):** a retry loop is a trimmed normalized `command` with at least
`N = 3` `run_failed` observations in one session and no later `run_succeeded` observation for that
command in the active trailing window. Qualification happens per `(command, session_id)` before
aggregating qualifying sessions into a command cluster, so three failures split across sessions do
not qualify. Empty commands and non-run observations are ignored. `sessions`, `events`,
`first_seen`, and `last_seen` cover the qualifying abandoned failures, and output is ordered by
qualifying sessions descending, latest `last_seen` descending, then command ascending. Persisted
clusters retain `score = 0.0`; the Phase 3 ranker consumes these counts and timestamps for global
ranking.

**D-04@1 decision (2026-10-16):** a hook denial finding is an org-rule-guard rule the hook denied
in at least `N = 2` distinct sessions inside the active trailing window — the same recurrence bar
as `D-01`/`D-02`, because one denial is the gate working and cross-session recurrence is the
friction. The detector's input is the `hook_denial` evidence table (schema migration 8), which
`twill detect` refreshes wholesale from the rolling denial log on every run that selects `D-04`:
fields are re-redacted on the way in, the hook's `...Z` timestamps are normalized to the corpus
`ts_utc` shape, and the table always mirrors exactly the window that run read. The key is
`hook-denial:<rule_id>`; `sessions` counts distinct session ids, `events` counts denial records,
and there is no observation join — denials exist nowhere in the transcripts, which is why the
detector cannot degrade. A missing or unreadable log skips `D-04` with the reason (exit 0, the
`D-10` shape) while its clusters survive untouched, and `doctor` reports the log through the
denial reader's liveness probe. Session-hit, week-hit, and weekly-series queries use the same
membership rules; persisted clusters retain `score = 0.0` for the Phase 3 ranker.

**D-05@1 decision (2026-09-27):** D-05 pairs a `tool_rejected` observation with the immediately
following `user_turn_after_correction` observation in the same session. The pair is ignored when the
tool name or correction excerpt is empty, or when another observation intervenes. Its key is
`tool-rejected:<tool>:<redacted correction>`, bounded to 240 characters by the detector runner;
`sessions` counts distinct sessions and `events` counts rejected/correction pairs. There is no
recurrence threshold because a user correction is already a high-signal label. The first/last seen
timestamps use the rejected-call observation, and output is ordered by sessions descending, latest
`last_seen` descending, then key ascending. Session-hit, week-hit, and weekly-series queries use the
same pairing rule; persisted clusters retain `score = 0.0` for the Phase 3 ranker.

**D-06@1 decision (2026-09-27):** D-06 pairs an `interrupt` observation with the immediately
following `user_turn_after_correction` observation in the same session. The pair is ignored when the
correction excerpt is empty or when another observation intervenes; adjacency is determined by raw
observation order (`obs_id`), not timestamps. Its key is `interrupt:<redacted correction>`, bounded to
240 characters by the detector runner. `sessions` counts distinct sessions and `events` counts
interrupt/correction pairs. There is no recurrence threshold because a corrective user turn is
already a high-signal label. The first/last seen timestamps use the interrupt observation, and output
is ordered by sessions descending, latest `last_seen` descending, then key ascending. Session-hit,
week-hit, and weekly-series queries use the same pairing rule; persisted clusters retain `score = 0.0`
for the Phase 3 ranker.

**D-07@1 decision (2026-09-27):** D-07 emits two rediscovery cluster families. A trimmed non-empty
`file_read.path` qualifies when it appears in at least two distinct sessions and two distinct UTC
calendar dates in the active window; `file_edit`, `file_write`, and `file_changed` observations for
that path suppress the file finding for the window. A trimmed non-empty command from `run`,
`run_succeeded`, or `run_failed` qualifies when it appears in at least two distinct sessions. Keys are
`rediscovery:file:<path>` and `rediscovery:command:<command>`; `sessions`, `events`, and the first/last
timestamps cover the qualifying observations. Session-hit, week-hit, and weekly-series queries use
the same membership rules, and persisted clusters retain `score = 0.0` for the Phase 3 ranker.

**D-08@1 decision (2026-09-27):** D-08 emits two cluster families over live indexed rule documents,
where a document names a program or host when its indexed `rule_fts` text contains it as an FTS
phrase. The binary family joins that naming relation to D-01's qualification — a program with
`command not found` `run_failed` observations in at least two distinct sessions inside the active
window is proven absent from PATH by the agents still trying to run it — and emits
`stale-rule:binary:<program>:<path>` per naming document, with `sessions`, `events`, and the
first/last timestamps of those failures. The host family emits `stale-rule:host:<host>:<path>`
with zero counts and the document's `indexed_at` for a host that produced observations before the
window but none inside it while a live document still names it; a host with no observations at all
is not retired, because nothing proved it existed, so the family stays dormant until Phase 7's
multi-host pulls land. Session-hit, week-hit, and weekly-series queries cover the binary family
only. Output is ordered by sessions descending, latest `last_seen` descending, then key ascending,
and persisted clusters retain `score = 0.0` for the Phase 3 ranker.

**D-09@1 decision (2026-09-24):** D-09 emits one cluster for each live indexed rule document whose
newest `last_read_by_agent` value for its content hash is missing or earlier than the trailing-window
start and which has no matching `file_read` observation in the window. Reading either copy of identical
content marks that content read, and stale rows are excluded. The key is `unread-rule-doc:<path>`;
`sessions` and `events` are zero because an unread document has no contributing observations, while
`first_seen` and `last_seen` use its indexed timestamp. Output is ordered by newest indexed document
first and then key, making the rule-decay report deterministic. D-09 is a rule-corpus finding for the
decay report, not evidence for a new operational lesson.


**Digest shape, from the first version:** every line carries the exact command that re-derives it;
the report is a week-over-week diff (new / worsening / improving / gone) rather than a standing top
ten; and a clean week says so explicitly and lists the detectors that ran, so silence is never
ambiguous between "nothing found" and "nothing ran".

**Dead-man's switch:** `doctor` fails when 24 h pass with transcript files arriving and zero
observations ingested, or when `parse_shape` drifts beyond tolerance against its trailing median.

**parse_shape drift alarm decision (2026-09-27):** the trailing-median comparison is a read-only
`doctor` check (`parse_shape_drift`) computed from the `parse_shape` series, per source. "Current"
is the newest two runs pooled — one sparse ingest (a lone settled append of three records) must not
read as a vanished type, the same two-consecutive-samples rule as the zero-output verdict. The
trailing median is the lower median of each record type's per-run counts over the eight runs before
those: a type is **vanished** when that median is positive (presence in a strict majority of the
window — this is the tolerance §8.2 names) and the pooled current count is zero, and **new** when
the pooled count is positive while the type appears nowhere in the window. Three history runs arm
the comparison; fewer, or no rows at all, is healthy and says why. Runs are the unit (parse_shape@1),
so a source's series skips runs that parsed nothing new for it, and the age of the newest run stays
the dead-man's switch's question, not this check's. Any finding is broken with the source and type
names. Because the window trails, an un-acted-upon change stops alarming once it becomes the new
norm — the loud catch at the moment of change is this alarm's job; the weekly digest and the
dead-man's switch carry the persistent signals.

**Completion criteria:** each detector has a fixture-driven test with a known expected count; the
digest for the last 30 days reproduces the three known-true findings from the 2026-09-19 probe
(`sqlite3` 1,096 / `bf` 697 / `go` 632 sessions, ±5% for parser differences) — a real regression oracle.
**Does NOT include:** ranking against existing rules, lessons, LLM.

### Phase 3: Rule corpus + ranking + coverage
**Delivers:** `rulecorpus` indexing of MEMORY.md + leaves, CLAUDE.md, repo `AGENTS.md`, skills;
coverage matching; scoring; `D-07` rediscovery, `D-08` stale-rule (a rule naming a binary absent
from PATH or a retired host), `D-09` unread rule docs. Plus three ranking inputs that decide what
a human actually reads:

- **Waste attribution** — `session_usage` joined to clusters, so the digest ranks by estimated
  tokens and dollars burned rather than by raw count. Attribution across a session that hit several
  frictions is proportional and is labelled an estimate wherever it is shown.
- **Waste-attribution decision (2026-09-24):** each successful detector run persists the distinct
  sessions that contributed to each current cluster. A session's aggregate input, output, and
  cache-read tokens plus source-reported dollar cost are divided equally across every distinct
  cluster it hit, across all detectors; repeated observations of one cluster do not increase its
  share. The global denominator includes hit clusters whose usage is unavailable. A token component
  or dollar estimate is unavailable when any contributing session lacks that measure, rather than
  treating missing usage as zero. JSON fields carry an `estimated_` prefix and human output repeats
  `estimated`; neither surface presents an allocated figure as observed spend.
- **Weekly waste decision (2026-09-27):** `cluster_week.est_waste_usd` applies the same equal-split
  rule per (cluster, ISO week) cell. A session's dollar cost is divided equally across every distinct
  persisted cluster-week cell it hit across all detectors — repeated observations within one week do
  not increase that week's share, and weeks outside the re-derived trailing window keep their last
  value. The distinct contributing sessions per cell come from each detector's session-hit SQL run
  over one week at a time (the same query the current-window attribution persists), and a cell's
  estimate is NULL when any session contributing that week lacks a known cost — as is a persisted
  cell inside the window that the re-derivation finds no contributing session for. Only detectors that
  define session-hit SQL attribute; a detector whose hit query fails is skipped for the pass and its
  rows keep their previous estimate, the same isolation a failed detector run gets. The pass runs
  with the weekly aggregation on every `twill detect`, over the full registered selection even when
  `--only` narrows the cluster refresh, so a partial run never shrinks the denominators.
- **Change-point detection** (`trend`) — weekly rates per signature in `cluster_week`, flagging new
  and accelerating friction against its own trailing band. **EWMA, not CUSUM** — the decision is
  made here so an implementer does not have to: CUSUM needs a tuned reference shift per signature,
  and with weekly buckets over a corpus this size an exponentially-weighted mean plus a band is
  both sufficient and inspectable. Chronic-but-flat problems stop crowding out emerging ones. Needs
  ~6 weeks of history before it reports, and says so until then.
  The Phase 2 digest already compares this week against last week; that stays a two-window
  comparison computed at render time, while `cluster_week` is the durable series statistics run
  over. The overlap is deliberate — the digest must work in week two, long before a trailing band
  means anything.
- **Rule earnings & decay report** (`twill rules`) — the inverted view: per existing rule, the
  clusters it covers, whether those recurrences went up or down, when it was last read, and a
  deletion candidate list. This is the only output that *shrinks* the context budget, and it is why
  `D-09` exists: 424 of 562 memory files went unread in the month before TWILL was planned.

**Ranking decision (2026-09-24):** after coverage refresh, persist
`score = 4 * log1p(sessions) + log1p(events) + 2 ** (-age_days / window_days)` for every
cluster. The fourfold breadth term keeps distinct sessions primary without letting one
pathological session's event count dominate; the recency term gives a one-window half-life.
A malformed `last_seen` contributes zero recency rather than failing a review pass. Sort by
that score, then by sessions, events, `last_seen`, detector id, and key for deterministic ties.
Coverage and review state are hard gates, not score weights: top-K is applied only to open,
uncovered clusters; covered clusters remain in the escalation lane; and a `dismissed` row
never returns to the candidate lane, regardless of its score or later detector refresh.
**Completion criteria:** `twill rank --json` marks a seeded cluster as covered by a seeded rule file
and leaves an uncovered one open; `D-08` finds the known live contradiction (MEMORY.md still tells
agents `bf`, never `br`, while CLAUDE.md made `bead` canonical on 2026-08-14).
**Does NOT include:** any writing of lessons.

**Covered-recurrence decision (2026-09-28):** a live covered cluster with a
non-zero session count is an escalation lane item. `twill rank --json` exposes
it under `escalations`, while `twill explain` receives only the uncovered
`clusters` lane. The weekly digest carries the same item under
`covered_escalations` with `detector`, `key`, `covered_by`, `state`, and
current/previous week counts; it is not also emitted as a normal finding.

### Phase 4: Explain
**Delivers:** bounded prompt builder, `claude -p` invocation with `CLAUDE_CODE_*` unset, strict JSON
schema, validation, draft lesson files, `twill explain --dry-run` (prompt to stdout, no spawn), and
a **backtest block on every draft** — the same detector replayed over the trailing 180 days, so a
reviewer can tell a standing problem from one bad week before spending attention on it. A draft with
no backtest cannot be reviewed; a backtest that finds nothing earlier is shown as such rather than
blocking, because genuinely new friction has no history.
**Completion criteria:** a golden-prompt test (prompt bytes stable for fixed input); schema-invalid
output produces zero lessons and exit 4; `--dry-run` output contains no fixture secret; one real
weekly run produces ≥ 1 reviewable draft lesson.
**Does NOT include:** routing, apply, measurement.
**Backtest decision (2026-09-24):** the replay re-runs the drafting detector's own `cluster_sql`
over the trailing 180 days, and the block's `sessions`/`first_seen` come from that replay — not
from raw observation counting, so a key the detector's own ≥2-session bar would not emit over the
long window shows the empty block even when observations exist. `weeks_present` counts the
distinct ISO weeks (UTC) of the observations the cluster's membership rule selects inside the
same window, rather than re-running the detector once per week: a per-week replay inherits the
`HAVING` bar and would read one-session-per-week chronic friction as "never present". An empty
replay result renders `sessions: 0, first_seen: null, weeks_present: 0` and the draft still
ships — genuinely new friction has no history. Week selection is detector-owned, uses ISO UTC
weeks, and has a separate `backtest_sha` stamp in `detector_run`; changing it under the same
version is refused rather than silently rewriting lesson history. A detector that cannot be
replayed, or a replay that errors, fails the whole write: no lesson is drafted from a backtest
TWILL could not run. The connection-less writer (synthetic sources that never came from the
database) renders the
same empty block.

### Phase 5: Route + apply + review states
**Delivers:** routing recommendation per lesson, `twill apply <id>` emitting the exact
`bead create` command for the owning repo (never executing it), state transitions
`accept`/`apply`/`unapply`/`dismiss`, `twill lessons` listing, and the **guard generator**: each lesson ships
the mechanical artifact that would stop it at its recommended layer — an `org-rule-guard`/ICG
matcher fragment, a wrapper-script skeleton, a gate line, an `AGENTS.md` paragraph, or a memory leaf
with frontmatter — plus an environment-fix proposal, a skill fragment, or a retrieval-only record —
written to `guards/<lesson-id>.*` inside TWILL and installed by nobody but a human. Prose describes
a rule; an artifact is one someone can actually adopt in a minute. Retrieval-only records explicitly
carry `direct_change: false` and do not create an owner-repo bead.
**Completion criteria:** state machine tests including the refusal to auto-accept; an applied lesson
records layer + timestamp and an owner bead for direct changes; the open-path test proves no write
outside TWILL's two trees.
**Routing decision (2026-09-24):** the router owns the exact strongest-to-weakest tuple
`environment`, `hook`, `wrapper`, `skill`, `agents_md`, `memory`, `retrieval_only` and records the
strongest layer justified by structured cluster identity, never by the model-authored summary. A
`D-01 command-not-found:*` cluster proves an environment defect and recommends installing or repairing
the command. Other generic recurrence clusters do not yet identify a deterministic prevention point, so
they recommend `retrieval_only` rather than inventing a stronger intervention; detector-specific
policies may strengthen this as their structured evidence becomes available. Every new draft carries
a non-null recommendation and a bounded `routing.reason`; D-09 and D-10 never become lessons.
**Does NOT include:** escalation logic.

### Phase 6: Measure, escalate, retire — and self-measurement
**Delivers:** `twill measure` (daily), measurement mirror files, escalation rule (recurrence not down
≥ 50% after 21 days → propose the next-stronger layer), retirement rule (0 occurrences for 90 days
*and* the rule doc unread for 90 days → propose retire, fed by the Phase 3 rule-earnings report),
and the digest's own health line: lessons drafted / accepted / applied / resolved in the last 60 days.
Also **`twill brief <repo>`**: the pull-only pre-flight — what historically bites agents working in
this repo or launch dir, from accepted lessons and open clusters, rendered as plain text a human or
an agent can read on request. Pull, never push: nothing here is injected into a prompt by TWILL.
**Measurement decision (2026-09-24):** each accepted or applied lesson is replayed over the
trailing seven-day UTC window; one point is recorded per lesson per UTC day, so a same-day rerun
replaces that day's point without losing earlier history. Draft and terminal lessons receive no new
points, while their existing mirror history is retained. The versioned JSONL mirror is authoritative
for recovery: `twill measure` reconciles it into the derived table before recording new points, and
all paths resolve through the validated external `artifacts_root`.

**Covered-cluster measurement decision (2026-09-28):** covered clusters do
not receive synthetic lesson ids and never create lesson mirror files. The
daily measure JSON instead reports `covered_clusters` snapshots shaped as
`{cluster_id, detector_id, key, covered_by, measured_at, window_days, sessions,
events}`. Their durable history is the detector-owned `cluster_week` series;
the snapshot is replayed from observations over the same trailing window and
only includes live-rule, open/escalation rows.
**Completion criteria:** a simulated series drives escalate and retire deterministically in tests;
the digest names its own zero-output state loudly if no lesson reached `applied` in 60 days.
**Does NOT include:** other hosts, retrieval surface.

### Phase 7: Other hosts
**Delivers:** host-local reporting — Open Question 4 is resolved (2026-10-16): a TWILL on each host
reads only that host's transcripts, and what reaches codinghome is the bounded, redacted artifact
stream over the private artifacts repository (§7.3; never via the archive's `mirror/`), never
transcript text. TWILL gains no network path and no credential for reaching another host (§3, §11).
The host column is populated locally on each reporting host. The bounded record schema,
retention, attribution, and `doctor` stale-host rules are pinned in
`docs/notes/host-report-contract.md` before reporter or importer implementation.
**Completion criteria:** a cross-host detector reports a signature seen on ≥ 2 hosts; a silent host
degrades to "stale host", never to a failed run.
**Does NOT include:** anything pushing to those hosts, and no transfer of transcript text in either
direction.

**D-11@1 decision (2026-10-17):** a systemic signature is one `signature_sha256` (within
`twill-normalized-signature-sha256/v1`) for which ≥ 2 distinct hosts hold accepted evidence in the
detect window. The detector counts distinct hosts, never summed session counts (a session spanning
two dates already double-counts in the daily sums), so the runner's `sessions` column carries the
distinct-host count for D-11 and `events` the summed capped counts as the volume signal. D-11 reads
the importer's `host_report_bucket` rows (`twill_crosshost` holds the contract-pinned storage shape)
and composes into `twill detect`'s registry only while at least one accepted host report exists —
until the importer lands it stays out of `REGISTRY` and the doctor self-test fixture, so no existing
database or replay sees a table it never migrated to. No session ids are invented from derived
counts, so a D-11 cluster is digest/report evidence whose review happens on the reporting hosts,
and it never seeds a lesson.
The detector's day buckets overlap the requested UTC window by date; the edge day's capped event
count cannot be split at an hour boundary. `twill detect` reports each systemic hash with its
contributing host IDs, evidence dates, and accepted-report heartbeat freshness, including stale
contributors. The finding never claims missing hosts had zero events or that fleet coverage is
complete. D-11 is excluded from new-lesson ranking and Explain because aggregates supply no
transcript excerpts or session identities.

### Phase 8: Cluster-hosted recall service
**Delivers:** the read-only service of §6.6 — a Deployment with an internal poll loop that pulls the
private lessons repository, rebuilds a disposable FTS projection, and answers two queries (by repo,
by error signature) behind a bearer token on the cluster's existing Traefik. Plus the
WARP-compatible export, and the NEEDLE-side call on failure.
**Completion criteria (same commit):** a worker on a host other than codinghome gets an answer for a
repo it has never touched; the projection rebuilds from an empty volume without manual steps; the
image is a pinned semver tag from `containers/twill-serve/VERSION`; manifests are ArgoCD-synced and
the deployment commit is recorded on the owning bead; no `Job`/`CronJob`, no new Tailscale-exposed
Service, no injection anywhere.
**Does NOT include:** ranking or distillation in the cluster — the service serves what codinghome
decided. **Superseded 2026-10-16 before it started:** WARP's live recall surface triggered §6.6's
subsumption conditional, so the service this phase describes is not built — what remains is lesson
delivery toward NEEDLE's kernel, gated on NEEDLE N-T09's intake contract (§16, Open Question 3).

### Phase 9: Execution continuity and autonomy analysis

**Admission and boundary (2026-10-23):** the operator authorized this capability and its worker
implementation batch. This is an additive TWILL phase; Phases 0-8, existing proposal holds and the
external lesson-delivery gate retain their current status. The scope is detection, evidence review
and measurement. Installing learned rules or repairing an execution supervisor is separate work.
No real session, incident narrative, project-specific policy or evaluation label is committed here.

**9A — Reconstruct interactions.** Extend Claude and Codex source adapters with the separate
§7.1.1 contract. Capture actual ordinary requests, assistant terminal replies, question/answer
pairs including answers inside tool results, source provenance and explicit interruption states.
Main-agent and delegated turns remain distinguishable. Deduplicate repeated provider messages;
resolve an answer to its actual question rather than its position in a wrapper. Source-specific
completed-turn metadata establishes terminality: `final_answer` or `end_turn`-like text alone does
not. Missing, unknown or contradictory boundaries are retained as unknown. Use source-native
terminal records where present. A versioned optional, operator-configured adapter may inspect the
provider's own local history SQLite read-only to confirm a completed turn and its final item; it
must use a consistent snapshot, refuse unsupported schema shapes, and never write or repair that
source. This is not an archive-derived index and adds no archive dependency. Without that optional
source, supported JSONL still ingests; uncertain terminality remains review-only.

**9B — Derive outcome and authority evidence.** Build episodes from source-linked interactions,
keeping objective, explicit authorization, scope restrictions, settled decisions, outstanding
questions, external waits, pending actions and observed completion distinct. Carry authority across
status exchanges and explicit same-outcome resumptions; split on a replacement, cancellation or
material scope change. A proposal label, recorded permission hold or explicit restriction defeats
inferred permission. Neither assistant promises, model conclusions, silence nor a later generic
"continue" establishes original authority. Current rule documents support coverage and routing;
only captured historical instructions/answers or a versioned instruction record with an effective
time can establish what authority existed then. Missing historical policy stays unknown. Action
and resource equivalence is conservative and versioned; semantic uncertainty causes abstention.

**9C — Detect candidate families.** Reserve `D-12` unnecessary next-action handoff, `D-13` repeated
approval for a settled action, `D-14` known in-scope defect offered as optional work, `D-15` status
exchange followed by evidenced outcome abandonment, and `D-16` blocker claim contradicted by
recorded capability/check evidence. Start each at version 1; use the existing registry, query
families, provenance stamps and failure isolation. The existing `twill detect` first runs a
deterministic candidate pass that writes `autonomy_assessment` independently of the registry's supported projection, so unreviewed signals
are discoverable even when no supported cluster exists. Phrase matches shortlist candidates only.
Use stable cross-session cluster keys from family plus normalized action/resource class, excluding
session/episode ids, source paths and free-form prose; retain episode ids only in evidence joins.
D-12/D-13/D-14 support needs a proven terminal reply, captured applicable authority, a concrete
unmet action/acceptance boundary, scope-equivalent proposed continuation and no evidenced reason
to stop. D-15 instead requires affirmative abandonment/re-approval evidence tied to the still-active
authorized objective and the status exchange; a normal terminal status answer, or elapsed time
without continuation, does not prove abandonment. D-16 requires a captured authorized pending
action and the contradictory recorded check; it need not contain an offered continuation.
D-14 requires acknowledgement of a defect that impedes the authorized outcome; extra features
are excluded. D-16 requires an actual recorded contradiction under matching access/capability
conditions; a check that was never run makes a claim unverified, not false. Later success with
new credentials, new approval or changed conditions is not retroactive proof. Multiple detectors
may reference one episode, but aggregate intervention totals deduplicate the underlying exchange.

Keep `needs_review` candidates visible with omissions and disconfirming evidence. Support must
come from conservative captured evidence or an explicit operator adjudication with a reason and
source references; no model establishes permission or silently promotes a candidate. Registry
cluster/session/week/weekly/backtest queries consume only version-and-hash-matching supported
assessments, separately from candidate discovery. Dispositions are stable under unchanged replay,
versioned, and invalidated by changed inputs. An operator may
reverse an assessment without rewriting the immutable content of an accepted lesson.

**9D — Review through existing surfaces.** Add `twill autonomy [--window 30d] [--state STATE]
[--json]` to inspect candidates and evidence, and `twill autonomy review ID --disposition
supported|needs_review|dismissed --reason TEXT` for explicit operator adjudication. Mutating review
uses the existing lock, redaction, JSON/error and §7.1.1 artifact extension/durability rules. Human
acceptance of a lesson remains a separate action. Bounded evidence bundles carry request,
authority/answer, terminal behavior, continuation/outcome, disconfirmers, missingness, source
locators and an exact reproduction command. Only supported findings enter lesson ranking,
Explain, accepted-lesson backtests and supported-finding measurements; review-only candidates
remain in a separately labeled digest/CLI section. Recurrence still requires at least two distinct
qualifying sessions; one supported incident can be reviewed without manufacturing a lesson.

Reuse the existing Explain invocation, schema validation, shared `cluster_prompt_id`, redaction,
8 KiB per-cluster and 64 KiB total limits. It summarizes qualified evidence and proposes wording;
it does not adjudicate authority, select a routing layer from prose, or receive raw sessions.
Routing uses structured evidence and the established precedence. Missing proof of a deterministic
prevention point keeps `retrieval_only`; a supported covered recurrence is an escalation. Generated
rules and guard artifacts remain private until explicitly adopted in their owning layer.

**9E — Evaluate and measure impact.** Extend existing measure/trend/digest surfaces with eligible
execution-turn opportunities, terminal-state coverage, candidates by disposition, supported
findings, explicit human restart/approval exchanges and unknown/unassessed counts. Store raw
numerators and denominators by source, detector/analyzer version, time window and input coverage;
show rates only for comparable, nonzero known denominators. Annotation-based precision/abstention
reports use explicitly adjudicated cases, never unlabeled cases as negative examples. Report
observable elapsed time and token/cost attribution only where matching telemetry exists; missing
values are null, session totals are not wholly assigned to one exchange, and wall time is not
assumed to be wasted compute. Preserve intervention timestamps and comparable before/after windows
on the existing private measurement stream. Results show association, not automatic causal credit.

All replay queries (cluster, session-hit, week-hit, weekly and backtest) use the same supported
membership and current matching evidence versions. A changed rubric or parser requires an analyzer
and affected detector version bump; a stored model summary never changes a count. Historical
coverage gaps stay explicit: every replay window reports assessed/eligible coverage; absent
supported rows alongside unassessed or invalidated candidates is unknown, never a verified zero
or evidence for automatic resolution. No new model call, model backend, telemetry service, timer,
supervisor, public incident dataset, auto-applied policy or extra learning store is part of this phase.

**Completion criteria:** Scenarios 5-7 pass from raw-shaped synthetic source records through actual
CLI ingest, detection, adjudication, ranking, Explain dry-run, digest and measurement. The golden
corpus includes positives for all five families and negative controls for advice-only requests,
scope expansion, unresolved permissions, explicit cancellation, purchases, physical actions,
legitimate external waits, changed access, quoted instructions, worker boilerplate, delegated
handoffs, intermediate async prompts, incomplete sources and unavailable historical authority.
No false supported findings are allowed in those mandatory negative fixtures; ambiguous fixtures
must abstain. Public fixtures are authored synthetically, never copied or lightly anonymized from
real incidents. Append/rewrite/rebuild replay, retention, cap-induced abstention, secret/injection
fixtures, read-only provider access and all existing §10.2 gates pass. Existing §12 budgets apply
unchanged; stages report new input/coverage counters so dropped conversation evidence is visible.

**Worker delivery order:** interaction reconstruction → episode/authority derivation → candidate
families → evidence review and pipeline integration → evaluation and impact measurement. Each
owner includes its implementation, necessary tests, public contract/docs updates and required
verification. Shared parser/schema/registry/CLI edits are ordered by real dependencies; no bead is
created solely to run checks. No additional permission is needed for routine implementation
within this admitted boundary; a genuine scope expansion stays a proposal.

**Admitted implementation batch (2026-10-23):** each worker depends on its predecessor;
9A waits on planning owner `twill-0ff526bc` until this plan is verified and delivered. These
are implementation owners under the operator request, not unapproved discovery proposals.

| Slice | Owning bead | Delivered result |
|---|---|---|
| 9A | `twill-5b1f3778` | Reconstruct source-linked Claude and Codex execution interactions |
| 9B | `twill-22c1d3bc` | Derive conservative execution episodes and captured authority |
| 9C | `twill-9977ae8b` | Detect five evidence-backed autonomy failure families |
| 9D | `twill-7c871049` | Expose private autonomy evidence review through the learning pipeline |
| 9E | `twill-3c587c73` | Measure autonomy interventions with coverage and private adjudications |

### Opt-in dual-agent lifecycle

The separate improvement plan [learning-cycle.md](learning-cycle.md) owns all phases and acceptance
for autonomous create/experiment/apply/validate/invalidate. It is not an implicit expansion of Phases
5, 6 or 9. Its opt-in policy cannot accept legacy lessons or override human-maintained instructions.

## 10. Testing Strategy & Quality Gates

### 10.1 Test Levels

- **Unit:** JSONL parsing per source shape, cursor arithmetic (append/shrink/rewrite), redactor
  patterns, scoring, state machine.
- **Integration:** a fixture corpus of synthetic transcripts (clean, appended-between-runs,
  truncated, rewritten, secret-bearing, injection-bearing) driven through real ingest → detect →
  rank → digest.
- **Scenario:** one test per §5 scenario, including the archive-absent run (Scenario 2) and the
  kill-mid-ingest recovery (Scenario 3).
- **Property:** idempotency — ingest twice, assert identical rows; and monotonicity — a cursor never
  moves backwards except on an identity change.
- **Oracle:** the Phase 2 regression oracle against known real counts (§9, Phase 2).
- **Autonomy:** public synthetic positive/negative fixtures exercise Scenarios 5-7 end to end;
  private operator adjudications evaluate real-world precision and intervention rates without
  committing source evidence or treating missing labels as correct classifications.

### 10.2 Quality Gates (Stop-Ship)

- `pytest` green, `ruff` clean.
- **Secret-fixture test is mandatory and non-skippable**; a skipped or xfail'd redaction test fails the build.
- **Open-path test**: the whole test suite runs under an `open()`/`os.open` audit hook; any write
  outside this repository + the state dir + `artifacts_root`, or any read under the transcript
  archive, fails the run. Separate learning-controller tests permit only exact policy-approved
  managed target writes and prove the legacy boundary still rejects those writes.
- **Import audit**: the production tree may import only Python's standard library or modules in
  this repository; the runtime hook also rejects a third-party import made dynamically by a test
  or Python child.
- **Network audit**: Python-level network events fail the run. The only sanctioned network-capable
  process for legacy verbs is the local `claude -p` Explain child. The separate controller adds only
  the constrained provider subprocess exceptions tested by [learning-cycle.md](learning-cycle.md).
- **Artifact-containment gate** (three guards, because one is a promise and three are a mechanism):
  the engine repository `.gitignore`s the four artifact paths; the open-path harness fails on an
  artifact write *into* the repository tree; and `twill-ci` asserts the published tree contains no
  lesson, digest, measurement or guard file. The third one is the backstop that catches a run
  configured wrongly on a machine nobody is watching.
- Idempotency property test green.
- `twill doctor` exits 0 on the developer's own machine state before release.
- CI runs on Argo Workflows, the ardenone-cluster `ci` lane (`twill-ci` was on iad-ci, now retired; move-list row 60, not ported, tracked by `declarat-33d4f455`); GitHub Actions are forbidden org-wide.

## 11. Security & Threat Model

The attacker is not a person targeting TWILL; it is **the corpus itself**. Transcripts contain
credentials nobody meant to keep and text written by third parties (fetched pages, issue bodies,
tool output) that an agent later read.

| Threat | Vector | Mitigation | Test |
|---|---|---|---|
| Credential promoted into a searchable, prompt-bound artifact | token pasted into a session, captured as an excerpt | redactor before persistence; excerpts ≤ 240 chars; DB never committed, never leaves the host | secret-fixture test across DB, digests, lessons, prompt (§5 Scenario 4) |
| Prompt injection via transcript text | third-party text reaches the Explain prompt | clusters not sessions; excerpts framed as untrusted data; strict output schema; human acceptance gate | injection-bearing fixture asserts no schema deviation and no lesson auto-accepted |
| Poisoned lesson reaching agent context | a wrong lesson routed to CLAUDE.md/memory | TWILL never writes those files; human applies; measurement catches a non-fix | state-machine test refusing auto-accept |
| Content-fence breach | a lesson names a fenced entity (e.g. a third-party vendor feed under a licence that forbids naming it) | fence list checked in the redactor and again at lesson write | fence fixture test |
| Privilege creep | TWILL gaining write access it does not need | no credentials at all; read-only everywhere but two trees | open-path audit test |

**Secrets:** TWILL holds none — no OpenBao path, no token, no kubeconfig. It needs no credential to
do its job, and that is a design requirement rather than an accident. Any credential *observed* in a
transcript is redacted at the boundary; a lesson may record a retrieval path
(`secret/<cluster>/<app>/<key>`) but never a value, and nothing is ever echoed to stdout or a log.

## 12. Performance Budgets

Reference condition: codinghome (Hetzner EX44, NVMe), single process under the user slice with
`MemoryMax=2G`, `CPUQuota=100%`, while a NEEDLE fleet is running.

| Metric | Budget | Reference Condition | How Measured |
|---|---|---|---|
| Hourly ingest wall time | < 120 s p95 | steady state, ~60–120 newly settled sessions | `status.json` duration field, 7-day p95 |
| Single 10 MB session parse | < 5 s | cold page cache | `twill ingest --file <path> --time` |
| Peak RSS | < 500 MB | any verb | `systemd-run --scope` + `/proc/self/status` VmHWM in the test harness |
| Detect pass (all detectors, 30-day window) | < 20 s | ~1M observations | `twill detect --time` |
| DB size | < 2 GB at 12 months | 180-day retention, codinghome only | `du` recorded weekly in `status.json` |
| Explain weekly cost | ≤ 1 `claude -p` call, ≤ 64 KB prompt | top-10 clusters | prompt byte count asserted in the golden-prompt test |

A budget miss is a bug, not a tuning opportunity: the box has already been taken down by agents
consuming it (six OOM crashes in August), so exceeding RSS or wall time means the run aborts and
`doctor` reports it rather than degrading the host.

## 13. Operations (Deploy, Migration, Monitoring)

### 13.1 Deployment & Configuration

Install: `make install` symlinks `twill` into `~/.local/bin` and installs three systemd `--user` units
from `systemd/`. No container, no cluster — the data is host-local and so is the tool.

| Unit | Cadence | Verb |
|---|---|---|
| `twill-ingest.timer` | hourly | `twill ingest && twill detect` |
| `twill-measure.timer` | daily 06:00 | `twill measure && twill prune` |
| `twill-digest.timer` | weekly Mon 08:00 | `twill rank && twill explain && twill digest` |

Config: `~/.config/twill/config.toml` (settle window, retention, top-K, source globs, fence list,
model). Every value has a working default and a missing config file is not an error — **with one
exception: `artifacts_root`**, which has no default and must resolve outside this repository's tree
(§3). An unset or in-tree value aborts at startup rather than writing a lesson somewhere publishable. Non-interactive by
construction — all verbs are idempotent, `--json` everywhere, no prompts. If TWILL ever runs in a
cluster it is a Deployment with an internal loop; `kind: Job`/`kind: CronJob` are forbidden.

### 13.2 Migration

N/A — greenfield. Two explicit compatibility stances: TWILL does **not** import `graph.db` or
`episodes/` (independence, §2), and it starts from whatever transcripts exist on disk at first run,
accepting that history before that point is simply out of scope.

### 13.3 Monitoring & Health

`twill doctor` is the single health entry point: DB integrity, schema version, stale timers
(`status.json` age > 3× interval), cursor anomalies (`parse_errors`, `path_missing`), free disk,
rule-corpus staleness, detector self-test, which optional inputs of §6.5 are live, and the two
silent-death alarms — the dead-man's switch (transcripts arriving, zero observations for 24 h) and
`parse_shape` drift against its trailing median. Those two exist because a distiller that quietly
stops extracting looks exactly like a quiet week, and that is how this class of pipeline dies. Exit 0 healthy, 1 degraded, 2 broken. `status.json`
carries last-success timestamps per stage for the existing lab-health collector to pick up later
(allowlisted numeric fields only). The weekly digest doubles as the human health signal: if it ever
reports zero clusters *and* zero lessons for two consecutive weeks, TWILL itself is broken or the
environment is genuinely clean, and `doctor` is expected to say which.

## 14. API / Interface Design

```
twill ingest   [--limit N] [--file PATH] [--settle 2h] [--json]
twill detect   [--window 30d] [--detector D-01] [--json]
twill rank     [--top 10] [--json]
twill explain  [--top 10] [--dry-run] [--model MODEL] [--json]
twill digest   [--week YYYY-Www] [--stdout]
twill lessons  [--state draft|accepted|applied|resolved|escalated|retired] [--json]
twill rules    [--unread-days 90] [--deletion-candidates] [--json]   # rule earnings & decay
twill trend    [--detector D-02] [--weeks 12] [--new-only] [--json]  # change-point view
twill brief    <repo|launch-dir> [--top 10] [--json]                 # pull-only pre-flight
twill accept <id> | dismiss <id> --reason TEXT | apply <id> --layer LAYER [--bead ID] [--emit-guard]
twill unapply <id>   # `un-apply` is accepted as an alias after the owning layer reverts its change
twill autonomy [--window 30d] [--state supported|needs_review|dismissed] [--json]  # Phase 9
twill autonomy review ID --disposition supported|needs_review|dismissed --reason TEXT
twill measure  [--lesson ID] [--json]
twill prune    [--older-than 180d]
twill status   [--json]
twill doctor   [--rebuild] [--rescan-redaction] [--json]
```

Machine surface: every read verb accepts `--json` and emits a single JSON object with
`{schema_version, generated_at, data, warnings[]}`. Human surface: tables on stdout, warnings on stderr.

**Error contract:** `0` success · `1` runtime error (message on stderr, no partial commit) ·
`2` usage error · `3` lock held (`lock held by pid N since T`) · `4` validation failure (schema,
redaction, or detector self-test). Errors never print a credential-shaped value, and `--json` errors
are emitted as `{"error": {"code": N, "message": "...", "hint": "..."}}` so a caller never parses prose.

The opt-in `twill-learning` command surface and error/outcome contract are specified separately in
[learning-cycle.md §14](learning-cycle.md#14-api--interface-design); none changes the legacy verbs above.

## 15. Risk Register & Plan B

| # | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R1 | TWILL becomes another designed-but-dead pipeline (MANA, Reflect, the 09-01 learning beads still 0/7 landed) | High | High | Phase 6 self-measurement: the digest reports its own lessons-applied count and says so loudly at zero; Phase 2 ships value with no LLM at all |
| R2 | Digest noise — hundreds of clusters, none actionable | Medium | High | minimum session thresholds, top-K cap, coverage suppression, and dismissal with a reason that suppresses the cluster permanently |
| R3 | A secret reaches a committed lesson | Low | Severe | redactor at the persistence boundary, mandatory fixture test, DB never committed, ≤240-char excerpts |
| R4 | Explain drafts confident nonsense from thin evidence | Medium | Medium | evidence ids required, schema validation, human acceptance, and measurement that exposes a non-fix within 21 days |
| R5 | Parser drift as Claude Code / Codex transcript shapes change | Medium | Medium | per-source parser with fixture corpus; `parse_errors` surfaced by `doctor`; the Phase 2 oracle catches silent extraction loss |
| R6 | Ingest competes with the NEEDLE fleet for IO/memory | Low | High | single-process sequential parse, RSS budget, abort-on-miss, hourly not continuous |

**Plan B:** if the Explain step proves low-value — hallucinated or generic lessons that never reach
`applied` — drop it and keep TWILL deterministic: Detect + Rank + digest, with lessons written by
hand from the ranked evidence. The 2026-09-19 probe is the existence proof that the deterministic half
already produces true, actionable findings (three missing binaries across 2,400+ sessions, 75% of
memory files unread in a month) without a model in the loop. The reverse fallback also exists: if
detectors prove too noisy to rank mechanically, Explain can be pointed at raw cluster dumps for
triage-only summarization while routing stays manual.

## 16. Open Questions

1. **Resolved 2026-10-16:** the `utilities` repo — the second candidate, where `agent-secrets`
   already lives. `org-rule-guard` is extracted there (extraction 2026-09-05, log lifecycle
   bounded 2026-09-27) as the owner and
   installer of the hook, with the denial log pinned at
   `${XDG_STATE_HOME:-~/.local/state}/org-rule-guard/denials.jsonl` and the six-field record
   contract in its `README.md` (§6.5). TWILL owns only the read path. Hosts whose installed hook
   predates the log — codinghome included, until the utility is upgraded there — simply present no
   log; absence is the normal not-yet-live state, reported by `doctor`, never a failure.
2. **Which model and what weekly budget for Explain?** Owner: operator. Resolve by: Phase 4.
   Impact if wrong: either cost creep or lessons too thin to accept.
3. **~~Do accepted lessons feed WARP and/or NEEDLE's PromptBuilder~~** — **resolved 2026-10-16 by
   evidence, in two steps.** The serving half was decided 2026-09-21 (§6.6); its subsumption
   conditional has now triggered: WARP's F9 recall surface is live (`warp-recall` and `warp-ingest`
   running in iad-ci namespace `warp`, exposed through the `warp-recall-vpn` IngressRoute; verified
   2026-10-16), and §6.6 already fixed what that means — the TWILL cluster service is the thing
   that goes away, not a second store to reconcile. Fork **3a is moot** (there is no TWILL service
   to place on any cluster); fork **3b resolves to WARP subsumes serving**. That forces the
   consumer: WARP's accepted trust-ladder contract (`docs/notes/lesson-trust-ladder.md`,
   2026-09-24, implemented in `warp_context.trust`) and plan pin the writer — `lesson` events are
   authored by NEEDLE's kernel, the promotion authority, and its `POST /v1/ingest` is not a
   third-party lesson writer — so TWILL's lessons reach workers only through NEEDLE's kernel, and
   WARP's `lesson` schema (kind `lesson` with immutable trust transitions) applies downstream of
   that hop, not to TWILL directly. What remains is not an operator question but a tracked external
   deliverable: **NEEDLE N-T09** (kernel memory module and prompt/context adapter — this gate's
   "PromptBuilder") has not shipped and pins no lesson-intake schema yet, so there is no contract
   to export in and the gate stays shut. It is mirrored by WARP's `warp-257ee85e`, which closes
   only on N-T09's release. Exporting sooner would repeat the Reflect failure (an unsupervised
   writer degrading every prompt) with extra steps.
4. **Resolved 2026-10-16:** a host-local TWILL per box, reporting up — the SSH-pull candidate is
   foreclosed by requirements the plan has already locked rather than by a new preference: §2 (TWILL
   copies, retains and backs up nothing, so a pull would make it a transcript archive for other
   hosts' sessions), §3 (no network calls beyond the local `claude` CLI, no credential store access —
   reaching another host needs both), §6.6 (operator decision, 2026-09-21: transcripts are local and
   must not be copied anywhere) and §11 (TWILL holds no credentials, by design). A pull would also
   import other hosts' transcript text into codinghome's derived DB — the exact exposure §7.2 bounds,
   since a queryable index of transcript text is designed to be surfaced into future prompts. What
   crosses hosts is the bounded, redacted artifact stream over the §7.3 private-repository transport
   (the same transport the recall service reads), and a host with no live reporter is "stale", never
   a failure. The upstream record contract is specified in
   `docs/notes/host-report-contract.md` before any Phase 7 implementation.
5. **Is 180-day observation retention enough** to see annual or quarterly patterns, given the DB-size
   budget? Owner: operator. Resolve by: Phase 6. Impact if wrong: seasonal recurrences look like new
   findings every cycle.
6. **Should TWILL detect fabricated work** (a bead closed with no artifact, the "fake-done" taxonomy)?
   It is the highest-value detector class and the most likely to be wrong about a human's intent.
   Owner: operator. Resolve by: Phase 6. Impact if wrong: false accusations in a digest a human reads.
   Phase 9 does not resolve this question: an evidenced unnecessary handoff is not an accusation
   of fabricated work, and missing artifacts or absent completion telemetry never prove fabrication.
7. **Resolved 2026-09-28:** `utilities/friction-receipt` owns and installs the `SessionEnd` hook;
   it writes versioned receipts to `${XDG_STATE_HOME:-$HOME/.local/state}/twill/friction-receipts/`.
   TWILL owns only the read path, and the producer's format is pinned above.
8. **Resolved 2026-10-16:** the `icg catalog --json` command — the second candidate shape. ICG
   (bead `irrevers-94a42e7f`, closed) renders one versioned document, contract pinned by ICG's
   `docs/notes/event-catalog-json-api.md`: literal `format` (`icg-catalog/v2` today), a
   `catalog_digest` SHA-256 over the sorted event set as the drift signal, `pack_source`, and
   `never`/`always` entries keyed by (`pack`, `id`) — the same attribution a denial record
   carries, so D-10 needs no translation table. A shape change bumps `format` in the same commit,
   so the reader selects on `format` rather than assuming a version. That matters on this host:
   the installed `icg` release (0.1.63) predates the v2 bump and currently renders
   `icg-catalog/v1`; availability is not in question, but the reader must not hard-code v2 and
   must degrade on an unparseable or future format it does not recognize. Rule packs are never
   parsed here.

## 17. Revision History

| Date | Change | Author |
|---|---|---|
| 2026-09-19 | Initial draft from brief; name, independence, and raw-transcript input decided in session. | plan-author |
| 2026-09-19 | Adopted 9 of 10 `plan-idea-gen` finalists into the phases that own them (backtest P4, change-point + waste + rule-earnings P3, guard generator P5, reproduction-first digest + dead-man's switch P2, usage/shape extraction P1, `twill brief` P6, receipts as an optional input §6.5). The always/never event catalog was routed to **ICG** instead of being adopted here; `D-10` consumes it. Open Questions 7–8 added. | plan-idea-gen (bead twill-502355a3) |
| 2026-09-24 | Locked the ordered seven-layer routing precedence, the conservative generic-error fallback, and the per-lesson `routing.reason` contract. | opencode (bead twill-dd6383a5) |
| 2026-10-16 | Open Question 4 resolved: other hosts are covered by host-local TWILL reporting up through the §7.3 artifacts transport, never by pulling transcripts; §2's fleet-wide line and Phase 7's delivery reworded to match. | gate audit (bead twill-05a4374a) |
| 2026-10-23 | Authorized Phase 9 autonomy analysis: bounded interaction/authority evidence, five conservative detector families, private adjudication and impact measurement; added Scenarios 5-7 and a dependency-ordered worker boundary. Public mechanism and synthetic fixtures; private inputs and generated learnings. | operator request; planning bead twill-0ff526bc |
| 2026-11-11 | Delegate the explicitly enabled native dual-agent lesson lifecycle to learning-cycle.md; preserve legacy proposes-only commands, acceptance and audit boundaries. | operator request; twill-bff7b510 |


### Optional original-source feed decision (2026-11-12)

User direction to use the centralized transcript corpus admits `twill-d5d27089`:
an optional, separately scheduled producer may read original raw archive objects
and materialize bounded verified JSONL snapshots into an explicitly private
external feed. This extends the original source-enrollment decision and the
host-local reporting decision for this opt-in controller only. It does not
modify capture, depend on a graph/index, read the archive checkout from core,
or relax the public/private, import, network or archive-open audit guards.
The optional producer uses only LIST/GET, original-byte hash/size verification,
explicit scoped credential files and complete observed artifact generations.
Observed completeness never proves session/task completion. Stable current
paths change or withdraw on newer observed generations; immutable byte objects
and provenance remain private and bounded. Core parsing and learning keep
working with local sources when this optional feed is absent. Discovery has a
separate no-model cadence and fair resumable native-source queue. Concrete
operation and limits are specified in [learning-operations.md](../notes/learning-operations.md).

### Contextual learning and cache consumption decision (2026-11-14)

The authorized lifecycle now includes two distinct extraction passes. With
`two_pass.enabled`, normalized native Claude and Codex events produce bounded
intervention episodes, including multiline steering and interactive human answers.
This replaces narrow raw directive scans; existing extracted sources remain valid
inputs. Episodes retain neighboring assistant/tool events, native identity, exact
source hashes, and an explicitly unknown outcome when executor evidence is absent.
Historical steering supplies evidence, never present authority.

A native author and independent critic interpret episodes against frozen existing
guidance. Their strict, cited dispositions distinguish task-only requests, existing
coverage, code/configuration fixes, uncertain cases, and candidate lessons. An
interpretation cannot supply its own trusted oracle. New candidates enter the
existing independent experiment/apply/revalidate/remove lifecycle; unsupported
evaluators remain visible as needing evaluation. Exact durable human instructions
may use adherence plus guardrails; inferred generalizations require measured
improvement. Both providers remain mandatory. Interpretation has separate durable
daily and per-cycle native-call budgets, including version probes.

Raw cache reclamation requires a full completed parser cursor, an exact hash and
fingerprint receipt, durable compact evidence, and no live evidence owner. Missing
or malformed ownership state fails closed. Only producer-owned local cache bytes
can be reclaimed; remote originals and local interactive transcripts remain intact.
Consumed archive generation signatures prevent repeated export of reclaimed inputs;
new generations remain eligible. Calibration reviews and stage metrics stay in the
private artifacts repository. Completion of discovery or interpretation does not
claim a lesson was validated or applied.

### Useful production learning iteration (2026-11-14)

Owner `twill-b6e5818b` carries authentic hypotheses through independent dual-agent
experiments and fresh validation before claiming successful learning. Recover
native queued human steering, exclude injected goal wrappers, and preserve bounded
earlier human context. Explicitly selected reviews obey the ordinary evidence and
invocation budgets. One critique-driven revision is permitted with an independent
fresh critic. Medium-confidence inferred repository hypotheses are eligible for
trials, never direct application; the existing measured-improvement, holdout and
guardrail gates decide promotion. Explicit preferences retain their original
authority checks. New instruction scopes require actual repository provenance.
Other verified owned additions preserve source identity but still change the
evaluation context and require retesting. Credential redaction and persistent
reference-only privacy holds precede publication; neither privacy scanner is
bypassed. Independent suites remain separate from candidate-author suggestions.

A rejection remains terminal for its evaluated oracle. When independent review
establishes an oracle defect, an explicit operator binding to a revised suite
permits `reconsider` to create a separate, suite-pinned version. Preserve the
rejected parent and every prior report; copy only the unchanged source-backed
instruction and provenance. The child inherits no experiments, admission or
application and requires fresh dual-provider trials. An unchanged suite cannot
reopen a rejection, and routine cycles never invoke reconsideration.

Prose evaluations may require semantic judgment beyond literal assertions.
Freeze their source-grounded rubric and known valid/invalid controls independently
of candidate authors, and use tasks from before the human correction rather than
supplying the repair in the task. Two isolated native judges receive shuffled,
opaque output identities without candidate instructions, arm/provider labels or
control answers. Both must classify every control correctly and agree on each
trial; missing, malformed, uncertain or disagreeing assessments are errors that
block admission. Concrete assertions remain additional gates where appropriate.
Grade each case in a separate batch when trials are present; keep both judges
blinded within each batch. Bind cited output-line identities to exact source text
in the controller rather than asking judges to recreate quotations. Count every
judge call and bind the semantic harness in evidence freshness checks.
Exercise controls-only native calibration before spending the full trial budget.
This establishes behavior on the supplied tasks, not general production benefit.
