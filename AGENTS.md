# AGENTS.md — TWILL

Rules for any agent working in this repository. The home `CLAUDE.md` still applies; this file wins
where it is more specific.

## This repository is PUBLIC. Its output is not.

**Never commit a lesson, digest, measurement or guard artifact here.** They are distilled from
sessions across every repository on this host, including private ones, and redaction stops
credential values, not business context. They belong under `artifacts_root` — the separate private
repository `TWILL-lessons` (Forgejo only, no mirror, never public).

Three guards enforce this; do not weaken any of them:

1. `lessons/`, `digests/`, `measurements/`, `guards/` are gitignored here.
2. The open-path test harness fails on an artifact write into this tree.
3. `twill-ci` asserts the published checkout contains no artifact file.

`artifacts_root` has **no default**. Unset, or resolving inside this tree, is a startup error — not
a fallback to something convenient.

## Do not describe private systems

This tree is world-readable. Name a private repository if a test or invariant genuinely needs the
path (the independence assertions do), but do not document another private system's architecture,
credentials, topology or incident history here.

## Work tracking

`bead` (bead-rs), prefix `twill`; `.beads/config.json` + `.beads/checkpoint/` is the shape — never
run `bf` against it. Every repository change needs an owning bead; record the actual verification
commands and outcomes on it before closing. Descriptions are immutable, so a rescope is
close-and-recreate, never a note.

## The plan is the decision record

`docs/plan/plan.md` decides every fork inline. Do not write an ADR mid-build and do not re-open a
locked decision in a bead description — if you hit a fork the plan has not made, add it to §16 Open
Questions. A bead is work; an unresolved decision never is.

## Preserve the transcript-to-lesson evidence path

Ingestion integration tests must feed real transcript shapes through the CLI and assert detector
observations and evidence from that run. Do not seed normalized observations to demonstrate that
ingestion works; doing so previously hid a disconnected reader-to-detector path.

Use recorded executor status to classify command outcomes. Help text and examples printed by a
command are data and may mention failing exit codes even when the command succeeds.

Use the shared `cluster_prompt_id` for model-facing IDs and retain the original cluster identity
for evidence and backtests. Only evidence-backed clusters may enter explanation; unsupported or
ambiguous findings remain available for review. Keep lesson limits on decoded fields and body
lines, since JSON escaping can expand serialized front matter.

## Inherited prohibitions that bite here

- No `.github/workflows/*` — CI is Argo Workflows on the ardenone-cluster `ci` lane (namespace `ci`, shared templates under `declarative-config/k8s/ardenone-cluster/ci/`, triggers via `argo-events/ci-generic-sensor.yml` / `https://webhooks-ardenone-cluster.ardenone.com/ci-push`). iad-ci is retired (2026-12-08). `twill-ci` is `ci-move-list.md` row 60: not ported to ardenone-cluster, tracked by `declarat-33d4f455`.
- No `kind: Job` / `kind: CronJob` — a Deployment with an internal loop if this ever runs in-cluster.
- No `:latest` or bare-SHA image tags; pin a semver from `containers/<name>/VERSION`.
- Never force-push. Push only to Forgejo `origin`.
- Secrets travel by reference: a path, never a value — not in a file, commit, bead, log, or argv.
