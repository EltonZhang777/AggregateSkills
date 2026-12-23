# Final-review remediation

Read this reference after each final `/parallel-code-review` round, before deciding handoff, remediation, or completion. This reference is the sole normative source for complete-report handoff, preservation of blocked and incomplete reviews, the distinction between a one-track partial result and a per-root exception, permanent append-only records, approval ordering, retry and reconciliation, final-review completion gating, and the incremental final-review rounds defined below. The main skill supplies only review invocation and freeze mechanics.

## Complete-report handoff

Treat the complete track reports from `/parallel-code-review` as immutable review input. Preserve each report's track identity, route order, complete native content, finding order, and each finding's P0/P1/P2 severity and rationale exactly as received. Do not merge, remove, rerank, reclassify, or assign severity.

Hand every current complete track report unchanged, in route order, with its findings, native metadata, severities, and rationales preserved. Handoff does not decide the final-review gate. Preserve any blocked or incomplete state and missing-track evidence with the reports; an incomplete round remains incomplete and cannot become a normal pass through remediation. If every current complete report is clean, skip empty remediation. Handoff is evidence only; it does not make the final review pass.

## Partial results and per-root exceptions

An explicitly approved one-track partial review remains an incomplete final review. A **one-track partial result** has one complete track report and at least one missing track. Its partial-mode approval is not a root exception and does not authorize issue comments, status synchronization, or completion.

After every remediation code change, refresh the requirement and standards inputs, re-freeze the scope, checks, and exclusions, and rerun every routed track; reports from before the change are historical only. Verify the refreshed `manifest.checks` and `manifest.exclusions` contain exactly the recorded entries before dispatch. A rerun that remains partial requires a new partial-mode approval bound to its latest blocked artifact. Show its new blocked result when requesting that approval; the prior partial-mode approval and artifact are historical only.

A **per-root exception** is a separate approval that lets a current one-track partial result proceed through root status synchronization after its complete current report has no unhandled P0/P1 findings and final verification passes. It requires the permanent append-only record, does not make the review complete or passing, and authorizes no other GitHub writes. Only after the latest review is current and final verification is complete may the loop ask for a separate per-root user exception.

## Permanent append-only records

Before showing that request, invoke `/conventional-git-messages` with the target root repository's root `AGENTS.md` and the exact facts. Draft the complete wrapper and the exact report content; split it if needed. Show the proposed exception and report content. The request and final record series must name:

- the frozen scope: starting OID, final OID, manifest digest, and scope digest;
- the latest partial-mode approval source and evidence plus the blocked result path and SHA-256;
- the root-exception approval source and evidence, added after that approval;
- the missing track and the resulting loss of independence;
- the residual risk, including the review perspective that was not executed;
- the permanent partial state and its effect on completion;
- one complete completed-track report exactly as received, including its normalized findings and native metadata, unchanged.

Obtain the separate per-root exception approval. Add only its exact source and evidence to the record metadata, freeze the final comment series, and show it. Then request separate issue-comment write approval for that exact series; do not infer approval from the partial-mode approval, silence, or the task-start grant. After both approvals, write the approved append-only series verbatim; do not edit, delete, or rewrite a comment. If any content or part count changes, stop and obtain renewed approvals.

If the record exceeds one comment, split it into an ordered `part N/M` series. Each part carries its part label and only its slice; the series contains exactly one complete report, with no duplication, truncation, change, or omission. The exception is effective only when every part is confirmed.

## Retry and reconciliation

A stale final-review bundle makes its reports historical only; re-freeze from the original standards paths and refreshed requirement inputs, then rerun every routed track. Do not reuse a prior round's reports.

Re-read the root issue after each record write. If a write is uncertain, reconcile the existing comments before retrying; append only missing parts. Retry only clearly transient failures up to three total attempts, and stop before root status synchronization while any part is unresolved.

## Remediation procedure

For each review round:

Immediately before `/to-spec` or `/to-tickets` drafts each remediation Issue title or body, invoke `/conventional-git-messages` with the review reports, supplied facts, and the target repository's root `AGENTS.md` language rule, and use its draft. Apply its general Issue-title and concise, factual prose guidance where compatible with the required formats. Preserve `/to-spec`'s required body headings and order and `/to-tickets`' required body structure and short, descriptive titles; use Conventional syntax or prefixes for `/to-tickets` titles only when compatible with that constraint. Keep each skill's existing confirmation and Issue-write approval gates.

1. Read and follow the original `SKILL.md` for `/to-spec` using all complete track reports unchanged as input. Preserve its seam-confirmation gate before publication.
2. Read and follow the original `SKILL.md` for `/to-tickets`. Preserve its granularity, blocking-edge, and publication approval gates.
3. Consume each finding's P0/P1/P2 value from its originating track report; never reclassify it or assign a new severity. Use those reported severities for the existing approval, remediation, and deferral gates.
4. Publish P2 findings as low-priority tickets in the original `/to-tickets` format with `ready-for-agent` unchanged and add:

   ```markdown
   **Deferred:** yes — <UTC ISO-8601 timestamp to seconds>; excluded from the current `/spec-implement-loop` run
   ```

5. Show the complete P0/P1 batch, if any, and ask the user for approval. Execute only approved tickets. If approval is partial or absent for a non-empty batch, stop with a waiting-approval status.
6. Implement every approved P0/P1 ticket in the normal issue loop. Do not re-review a partial batch. Re-review only after the current batch is complete.

Count `review -> /to-spec -> /to-tickets -> fix -> commit -> repeat` rounds from 1. Allow at most three rounds. If round three still produces P0/P1 findings, create the final review spec, stop before another `/to-tickets` or fix pass, and report the current state for user approval.

Do not close or modify a parent issue inside `/to-tickets`; the outer loop updates root progress only after the approved work is verified.

## Completion gate

The final-review gate passes only when the frozen bundle is current and every routed track report is complete. A current review whose pinned requirements are missing, empty, whitespace-only, or `not_assessed` cannot pass the final-review gate, partial mode, or the per-root exception. A failed, stale, or incomplete parallel review cannot pass the final-review gate or normal root completion. The preservation rule in [Complete-report handoff](#complete-report-handoff) applies.

For an ordinary full round, when the current complete review has no unhandled P0/P1 findings after P2 tickets are recorded as deferred and final verification passes, mark it passed and sync the root issue to completed through root status synchronization under the task-start grant without a separate approval pause, using the same retry and reconciliation rules as ticket status sync; the separate root completion checkpoint still applies. A complete review skips the per-root exception. For an incremental round, the [incremental closure gate and truthful states](#incremental-closure-gate-and-truthful-states) applies as well: even when the current delta report is complete and clean, root status synchronization cannot occur unless every historical P0/P1 is currently resolved with appended evidence and none is reopened.

A per-root exception path remains incomplete until the separate per-root exception is approved and the complete append-only record is confirmed. Every record part must be confirmed before root status synchronization under the task-start grant without a separate approval pause, using the same retry and reconciliation rules as ticket status sync. After synchronization, the root completion checkpoint remains mandatory, and status synchronization never counts as approval to declare the root complete. At `root_checkpoint`, present the final evidence and pause for explicit approval. If the synced root status is already complete while approval is pending, leave it in place; if work resumes, reopen the root during the next status sync. Declining the exception or leaving its record incomplete keeps the root in `root_exception`; do not sync completed status.

## Incremental final-review rounds

The ordinary final-review rules above remain in force without change. Rounds 1-3 remain complete reviews of the full accumulated change, and a round-three P0/P1 result still stops the loop before another remediation or `/to-tickets` pass; an incremental round is never dispatched from that stop. This section owns incremental-review envelope authorization, eligibility, accounting, withdrawal and amendment, exact delta scope and freshness, incremental review inputs and report preservation, causal attribution for incremental findings and advisory observations, the historical finding ledger and preservation, resolution evidence and recurrence, and the incremental closure gate and truthful states. The existing [complete-report handoff](#complete-report-handoff), [partial results and per-root exceptions](#partial-results-and-per-root-exceptions), [permanent append-only records](#permanent-append-only-records), [retry and reconciliation](#retry-and-reconciliation), and ordinary [remediation procedure](#remediation-procedure) continue to apply to each incremental round and its reports.

### Incremental-review envelope authorization

An incremental-review envelope is an explicit user approval of how many additional incremental review rounds may be dispatched for each named root. For each covered root the workflow proposes a default maximum of three additional rounds. The user chooses the actual allowance and may explicitly approve fewer, more, or a different number for any named root. One approval may name multiple roots, but each root has its own independently counted allowance and consumption; an allowance never transfers to another root, and an unnamed root receives none.

The first envelope is requested and may be approved only after the round-three stop, after the user has separately approved the post-third-round remediation batch, and after that batch is complete and its required verification has passed. Approving remediation never supplies an incremental-review envelope by implication. Approving an envelope never authorizes repair of a new P0/P1 finding.

The envelope preauthorizes only rule-bounded incremental review dispatches inside the approved per-root allowance; it does not approve future candidate commits or object IDs. Before each dispatch the coordinator records the round number, the root's remaining allowance, the exact baseline and candidate object IDs, the frozen commit set and net diff, the historical status of any prior findings supplied for assessment, and the frozen inputs, and verifies that the round is eligible. The recorded object IDs then bind that round for traceability and freshness. No additional per-round user approval is needed merely to dispatch an eligible next round inside an active allowance; every approval and eligibility rule in this section still applies.

### Incremental round eligibility and dispatch

An incremental round is eligible to dispatch only when all of the following hold:

- the root has an active incremental-review envelope with at least one unconsumed slot after applying every recorded withdrawal and amendment that precedes dispatch;
- the remediation batch that produced the delta's changes was separately approved under the ordinary P0/P1 approval gate, is complete, and its required verification has passed;
- the delta and its frozen record pass every rule in [Exact delta scope, baseline, and freshness](#exact-delta-scope-baseline-and-freshness);
- the inputs, routed tracks, and freeze pass [Incremental review inputs and report preservation](#incremental-review-inputs-and-report-preservation).

Inside an active allowance, once an approved remediation batch is complete and its required verification has passed, the coordinator dispatches the next eligible incremental round without asking for fresh per-round user approval. Remaining allowance alone never authorizes a dispatch: an unapproved change, a new P0/P1 finding's repair without its separate approval, an exhausted or withdrawn allowance, a stale or out-of-scope delta, or a missing required input blocks the round. When a slot is available but eligibility fails, report the exact block and do not dispatch; when the allowance is exhausted, stop and request fresh explicit approval. A block before dispatch consumes no slot.

### Envelope accounting, exhaustion, and expiry

- A dispatched incremental round consumes exactly one slot on dispatch, regardless of whether its result is clean, contains only P2 findings, contains P0/P1 findings, is incomplete, or explicitly abstains. The slot stays consumed.
- A round blocked before dispatch consumes no slot and is recorded as blocked evidence; it is not a dispatched round and takes no round number.
- An abnormal runtime failure retried for the same frozen request and scope consumes no additional slot; the retry remains part of the same dispatched round and keeps its round number. A retry after the candidate or delta changes is not the same frozen scope and follows [Changed candidate and replacement rounds](#changed-candidate-and-replacement-rounds).
- Round numbers continue per root from that root's consumed history. Ordinary rounds are 1, 2, and 3; incremental rounds begin at 4 and continue as 4, 5, 6, and onward across renewed envelopes, withdrawals, amendments, corrections, and later reopening of that root. Numbering never resets, and different roots number their own rounds separately.
- When an allowance is exhausted while findings remain unresolved, stop without starting another incremental round. Requesting another envelope after exhaustion is a fresh explicit approval, again proposed as a maximum of three rounds per named root by default.
- Unused slots expire when the root closes: a closed or reopened root never regains expired slots, and a later correction or reopening never revives them. Further incremental review after expiry needs a fresh explicit envelope.

### Prospective withdrawal and amendment

The user may at any time prospectively withdraw or amend the unspent allowance, per root, including reducing the allowance, increasing it, removing a named root, or adding a root. Record every withdrawal or amendment as an appended authorization event linked to the original envelope approval; the original approval remains intact and is never edited, rewritten, or erased. Apply each change prospectively from its recorded position against the recorded dispatch boundaries:

- Undispatched rounds for a root stopped by a withdrawal, or by removal of that root, do not dispatch; the allowance stops at zero or at the reduced ceiling.
- An incremental round already dispatched before the change may finish, and its valid report remains current evidence; a withdrawal or amendment never makes an already dispatched valid round stale and never interrupts it.
- Reducing an allowance below the number of already consumed slots leaves zero remaining and restores no consumed slot. Consumed slots are never restored by withdrawal, amendment, a renewed envelope, reopening, or a correction.
- Increasing an allowance requires a fresh explicit user approval naming the new number; it never reverts silently to the default proposal or adds slots on its own.
- Removing a named root stops that root's undispatched rounds without transferring any allowance to another root. Adding or re-adding a root requires an explicit approval naming that root and its allowance.
- Withdrawal and amendment are budget control only: they do not revoke separately approved remediation, implementation, verification, valid reports, or the separate completion checkpoint, which remain governed by their own approvals. If a valid clean report still satisfies every other applicable closure condition, withdrawing only the remaining review budget does not prevent that report from reaching root status synchronization and the existing completion checkpoint. The user may still separately withdraw other approvals or decline completion at those gates.

### Exact delta scope, baseline, and freshness

For an incremental round, the exclusive baseline is the previous completed review round's frozen final object ID for that root, and the inclusive head is the new candidate final object ID. Resolve both to full commit object IDs; pass them as the exact Git range and require `git merge-base <baseline-oid> <candidate-oid>` to equal `<baseline-oid>`. A missing, unreadable, non-ancestor, or mismatched baseline or candidate blocks before dispatch; never substitute a merge-base, rebase, or widen the range to make it pass.

The round freezes the exact baseline and candidate object IDs, the exact commit set between them, the net diff, and the frozen inputs. The existing `/parallel-code-review` Git-range freeze over `<baseline-oid>...<candidate-oid>` provides the frozen patch, tree, included paths, and provenance; the coordinator records the exact commit set (the commits reachable from `<candidate-oid>` but not `<baseline-oid>`, as full object IDs) alongside that bundle identity. The included changes must be only approved remediation fixes for that root, including their actual code, tests, documentation, configuration, and generated changes. A fix that touches previously reviewed lines is still part of the new delta.

Block the round before dispatch when the delta is empty (no commits, no net diff, or empty patch), the baseline is not an ancestor of the candidate, or the commit set or net diff contains any unapproved or unrelated change for that root. A merge commit is allowed in the delta only when every commit and tree change it brings in belongs to the approved remediation set; a merge or other edit that introduces content outside the approved remediation commit set is content smuggling and blocks. Do not silently widen the range, include unapproved changes, or exclude inconvenient approved changes to resolve a block. An approved fix excluded by an exclusion still fails the freeze rather than disappearing from review.

After freeze, any byte change to the frozen bundle inputs makes the bundle stale under [Retry and reconciliation](#retry-and-reconciliation) and the existing freeze rules. A stale or inapplicable frozen round cannot provide current evidence.

### Changed candidate and replacement rounds

A frozen incremental round is bound to its recorded baseline, candidate object ID, commit set, net diff, and inputs. Any later change to the candidate object ID or to the delta makes that round's scope record and report inapplicable and blocks closure. A content-preserving rebase produces a different candidate object ID even when every reviewed byte is unchanged, so it cannot reuse the prior round's approval or report as evidence for the new candidate. Never report an old report, old approval, or old round record as covering changed code.

The prior dispatch remains consumed. To review the changed content, record the next eligible incremental round over the full delta from the recorded reviewed baseline (the frozen final object ID of the last completed round whose scope record remains valid) to the new candidate object ID, and dispatch it only if a remaining slot is available and every eligibility and scope rule passes. That replacement review consumes one of the remaining slots as a new dispatched round; it is not a free retry of the same frozen scope. If no slot remains, stop and request fresh explicit authorization for another envelope. The inapplicable report and its original round record remain preserved as historical evidence and are never rewritten.

### Incremental review inputs and report preservation

An incremental round uses the existing routed review process unchanged: the complete routed tracks, route order, review axes, severity scale, report envelope, freeze and provenance rules, freshness, report-completeness rules, and partial-result constraints. Do not add, remove, reorder, or substitute a track, and do not invoke a different review skill or contract for an incremental round. This reuses the existing `/parallel-code-review` contract and adds no new track, axes, severity scale, or standalone review-skill contract. Every routed track receives the same frozen delta bundle and its attestation.

Freeze the requirements governing the approved remediation and the prior reports or historical findings being assessed as pinned requirement inputs under the existing freeze rules; old reports are evidence for assessing the delta, not replacement reviews and not a substitute for any current routed track. When the approved remediation claims to resolve a historical finding, supply that finding and its claim to the routed reviewers as pinned context so they assess and report whether the approved delta actually resolves it at the candidate; the claim is not evidence of resolution. Pass `--require-requirements`; a round whose pinned requirements are missing, empty, whitespace-only, or `not_assessed` cannot pass. Apply the existing standards, checks, exclusions, and freshness rules to the delta bundle. A track report that is stale, failed, blocked, incomplete, missing, or unverified is not a complete current report and cannot pass.

Preserve every original complete track report and advisory observation as immutable evidence: track identity, route order, native content, finding order, native reported severity, rationale, and observation text remain exactly as received. Do not merge, remove, rerank, reclassify, regrade, or truncate a report or finding. Keep earlier reports as history; a later round's report never rewrites an earlier one.

### Causal attribution and advisory observations

A finding is in scope for an incremental round when the approved delta introduces the defect or materially increases its exposure, even if the failure manifests in an unchanged caller or another unchanged artifact. A regression caused or materially exposed by the approved delta is reported as a current finding at its reported severity even when the failure appears in an unchanged caller. Reviewers may read necessary surrounding context to understand and assess the approved fixes, but unchanged old code is not re-reviewed as current scope; the reviewed change scope remains the frozen delta.

A purely pre-existing defect discovered incidentally in untouched code while reading that context is an out-of-scope advisory observation. Preserve its verbatim text, source track and report context, native reported severity if one was given, rationale, and evidence. Display advisory observations prominently and separately from current findings, and never relabel or regrade one to fit the advisory rules. An advisory observation is not a current finding, a historical finding, an ordinary P2 deferred finding, or a closure blocker, and unless a separately authorized scope or mode includes it, it is not counted as any of those or allowed to block closure.

Current findings reported by a current complete incremental round follow the ordinary rules at their reported severity: a P0/P1 finding blocks closure and requires separate remediation approval before any fix starts, and a P2 finding is recorded as an ordinary deferred finding. The incremental-review envelope never authorizes repair of a new P0/P1 finding. An incomplete, blocked, or stale incremental report supplies no current findings to resolve or close anything.

### Historical finding ledger and preservation

Every original complete track report and advisory observation is preserved as immutable history under [Incremental review inputs and report preservation](#incremental-review-inputs-and-report-preservation), including its track identity, route order, native content, report context, finding order, native reported severity, rationale, and verbatim observation text. The historical finding ledger is append-only: it associates each finding with a stable identity and each sighting, report, evidence item, and later event with stable links without editing or replacing the original. Those links are traceability only and never become a competing report authority; the native reports remain the sole authority for what was reported, at what severity, in what order, and for what stated rationale. Entering incremental mode never deletes, downgrades, reclassifies, or forgets any historical finding. A later complete report that repeats or recurs a historical finding appends a new sighting linked to the same stable identity and prior finding; the new report and each new evidence item remain intact and are preserved separately, and a repeat never deduplicates by deleting, overwriting, or merging away the earlier report, sighting, or evidence. Historical P2 findings remain tracked as ordinary deferred tickets under the existing deferral rules and are never reclassified, downgraded, or counted as resolved; entering incremental mode or obtaining a clean later delta does not resolve them. Advisory observations remain outside the finding ledger and are preserved separately under [Causal attribution and advisory observations](#causal-attribution-and-advisory-observations).

### Resolution evidence and recurrence

A historical P0/P1 becomes resolved only when all three conditions below are recorded for its stable identity; satisfying only one or two, a generic clean delta, or the passage of later rounds is never sufficient.

1. The finding's approved remediation fix is included in the reviewed incremental delta: it belongs to the frozen commit set and net diff actually reviewed for that root. A different fix, an unreviewed or out-of-scope change, or a claim that some earlier change resolved it does not meet this condition.
2. The complete incremental routed review for that exact frozen delta explicitly confirms at the reviewed candidate that the fix resolves the finding. Every routed track report must be complete and current for that frozen delta; a remediation claim, a generic clean result, absence of a repeated finding, or reviewers' silence is not confirmation.
3. The cumulative root final verification passes for the whole accumulated root state, not only the delta or a per-ticket check. A per-delta check, a failed or not-run result, or an unverified claim is not a passing cumulative verification.

When all three conditions are recorded, append linked resolution evidence to the historical finding ledger that identifies the finding's stable identity and records the approved fix and delta provenance, the confirming report at the reviewed candidate, and the passing cumulative verification result. This appends an event and never edits or rewrites the original report, its original reported severity or rationale, or any earlier finding or evidence.

Until all three conditions are recorded, the historical P0/P1 remains unresolved and continues to block incremental closure even when the current frozen delta and every routed report for it are complete and clean. A fix reviewed without explicit confirmation, confirmation for a fix outside the reviewed delta, or confirmation without passing cumulative verification cannot append resolution evidence. Missing, failed, not run, incomplete, stale, or unverified evidence is not a pass.

A confirmed resolution remains effective for later closure and does not require unchanged closed work to be re-reviewed in every later incremental round. It is reconsidered only when reliable, traceable new evidence tied to that finding shows recurrence or invalidation. A complete incremental report that reports the finding again or shows that its earlier fix does not resolve it can establish recurrence or invalidation; a reproduced cumulative root final-verification failure relevant to that finding is also reliable evidence. An unsupported assertion, speculation, a stale or incomplete report, or an unresolved dispute is not sufficient evidence. When such reliable evidence is recorded, append a linked reopened or currently-unresolved event to the same finding's history without erasing, deleting, or rewriting the earlier resolution evidence. The earlier resolution remains preserved as historical fact; the finding is now currently reopened or currently unresolved, and the prior resolution no longer supports closure. Only fresh appended resolution evidence satisfying all three conditions again can make the finding currently resolved. Later rounds over unchanged old work that do not address the reopened finding never clear its reopened or currently unresolved state.

Evidence or a reopened state is not authorization to start work. Evidence alone starts no remediation, verification, or review, consumes no incremental round, and never authorizes a new candidate or an empty-delta dispatch. Any later action still requires its own separate approval where applicable and every rule in [Incremental round eligibility and dispatch](#incremental-round-eligibility-and-dispatch).

### Incremental closure gate and truthful states

Incremental closure is permitted only when every existing applicable completion condition still holds and all of the following conditions hold:

- Every routed track report for the current frozen delta is complete and current. A stale, failed, blocked, missing, incomplete, partial, or unverified report is not a current complete report.
- The frozen delta has no unhandled current P0/P1 findings after ordinary P2 deferral.
- Every historical P0/P1 finding has appended resolution evidence meeting all three conditions in [Resolution evidence and recurrence](#resolution-evidence-and-recurrence), and none is currently reopened or unresolved.
- The full cumulative root final verification passes for the whole accumulated root state, not only the delta or a single ticket.
- All P2 findings, current and historical, are recorded as ordinary deferred tickets under the existing deferral rules.

These conditions are conjunctive: a clean delta alone, complete reports alone, passing delta checks alone, or evidence for a different round never substitutes for another missing condition. Resolution evidence appended for a historical finding remains effective as provided in [Resolution evidence and recurrence](#resolution-evidence-and-recurrence), but it does not substitute for a current delta report or the cumulative verification. Do not require a fresh full review of unchanged accumulated code merely to enter incremental mode or close after a valid incremental round. Earlier original complete reports remain preserved as history and evidence, while the current delta reports, appended resolution evidence, and cumulative verification supply closure. When every applicable condition holds, perform the existing root status synchronization under the task-start grant with the same retry and reconciliation rules; this synchronization never itself substitutes for the separate explicit root completion approval at `root_checkpoint`.

When every routed track report for the frozen delta is complete and clean and there are no unhandled current P0/P1 findings, but one or more historical P0/P1 findings remain unresolved, reopened, or lack complete appended resolution evidence, record the delta report truthfully as complete and clean for that frozen delta. Do not label that delta report incomplete or present the root as complete. The root and loop remain incomplete, waiting for approval or blocked for the specific cause; name each missing condition, such as a missing approved fix in a reviewed incremental delta, missing explicit reviewer confirmation, a failed, unavailable, or not-run cumulative root final verification, or an unresolved or reopened historical finding. Until every applicable closure condition holds, do not synchronize root status as completed and do not dispatch an empty-delta round against the same candidate or to manufacture another review. State the missing approval or evidence and stop without consuming a slot or assigning a round number.

Nothing in incremental mode relaxes the existing rules for stale, failed, blocked, missing, incomplete, or partial reports: each keeps its existing constraints, cannot pass or be presented as a complete pass, and cannot waive or clear an unresolved or reopened historical P0/P1. A partial-mode approval or per-root exception never waives an unresolved or reopened historical P0/P1. The per-root exception keeps its existing limited purpose and constraints: it does not make the one-track partial review complete or passing, and it may reach root status synchronization only when every historical P0/P1 is currently resolved with appended evidence and none is reopened. An unresolved or reopened historical P0/P1 blocks root status synchronization on that path as well.
