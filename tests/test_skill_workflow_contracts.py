"""Focused behavior contracts retained from the retired prerequisite checks."""

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def skill(name):
    return (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")


def skill_reference(name, filename):
    return (
        ROOT / "skills" / name / "references" / filename
    ).read_text(encoding="utf-8")


def section(text, heading):
    start = text.index(heading) + len(heading)
    end = text.find("\n## ", start)
    if heading.startswith("### "):
        same_level = text.find("\n### ", start)
        if same_level != -1 and (end == -1 or same_level < end):
            end = same_level
    return text[start:] if end == -1 else text[start:end]


class SkillPrerequisiteInvocationTests(unittest.TestCase):
    def test_all_entrypoints_put_the_bounded_invocation_rule_first(self):
        entrypoints = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertEqual(13, len(entrypoints))

        for path in entrypoints:
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("## Dependencies", text)
                dependencies = section(text, "## Dependencies")
                rule = " ".join(dependencies.strip().split("\n\n", 1)[0].split()).lower()

                required_concepts = (
                    "explicitly reaches a call",
                    "directly declared skill prerequisite",
                    "may proceed",
                    "disables implicit invocation",
                    "waives only",
                    "other prerequisite instructions",
                    "confirmation",
                    "authorization",
                    "security",
                    "safety",
                    "does not authorize transitive calls",
                    "new call steps",
                    "explicit prohibition",
                )
                missing = [phrase for phrase in required_concepts if phrase not in rule]
                self.assertEqual([], missing, f"{path}: incomplete or misplaced rule")

    def test_skill_scout_remains_plan_only(self):
        text = skill("skill-scout").lower()
        self.assertIn("return a selection plan to the caller", text)
        self.assertIn("does not invoke selected workflows", text)

    def test_user_only_workflows_keep_invocation_metadata(self):
        for name in (
            "extra-setup-matt-pocock-skills",
            "requirements-to-spec-tickets",
            "spec-implement-loop",
        ):
            with self.subTest(skill=name):
                frontmatter = skill(name).split("---", 2)[1]
                self.assertIn("disable-model-invocation: true", frontmatter)

    def test_implicit_discovery_remains_disabled_where_configured(self):
        for name in (
            "extra-setup-matt-pocock-skills",
            "requirements-to-spec-tickets",
            "review-duo",
            "skill-scout",
            "spec-implement-loop",
        ):
            with self.subTest(skill=name):
                policy = (ROOT / "skills" / name / "agents" / "openai.yaml").read_text(encoding="utf-8")
                self.assertIn("allow_implicit_invocation: false", policy)
def mentions_concepts(text, *concepts):
    return all(any(term in text for term in alternatives) for alternatives in concepts)


def sentence_with_concepts(text, *concepts):
    return next((sentence for sentence in re.split(r"(?<=[.!?])\s+", text) if mentions_concepts(
        sentence, *concepts,
    )), "")


def independent_work_continuation(text):
    sentence = sentence_with_concepts(
        text, ("independent", "unrelated"), ("phase", "group", "work"),
        ("continue", "continues", "continuing", "proceed", "proceeds", "proceeding",
         "remain eligible", "remain available", "keep running", "running"),
    )
    if re.search(
        r"\b(?:does not|doesn't|did not|didn't|cannot|can't|must not|mustn't|"
        r"may not|will not|won't|would not|wouldn't|should not|shouldn't|"
        r"is not|isn't|are not|aren't|was not|wasn't|were not|weren't|never|unable to)\s+"
        r"(?:(?:be\s+)?(?:able|allowed|permitted|authorized|expected|guaranteed)\s+to\s+)?"
        r"(?:continue|proceed|remain|run)\b",
        sentence,
    ) or re.search(
        r"\b(?:is|are|was|were|will be|may be)\s+"
        r"(?:blocked|prevented|barred|stopped|paused|prohibited|forbidden|unable)\s+"
        r"from\s+(?:continu\w*|proceed\w*|remain\w*|run\w*)\b",
        sentence,
    ):
        return ""
    return sentence


def clauses(text):
    return [clause.strip() for clause in re.split(
        r"\b(?:however|although|though|while|yet|except|unless|rather than)\b"
        r"|\bbut\b(?!\s+(?:only\s+)?(?:with|after|unless|when|if)\s+(?:a\s+)?"
        r"(?:separate|additional|own)(?:\s+user)?\s+approval)"
        r"|\band(?=\s+(?:does not|doesn't|cannot|can't|must not|never)\b)"
        r"|\band(?=\s+(?:commit(?:s)?|push(?:es)?)\b"
        r"(?:(?!\band\b)[^.!?])*\b(?:requir\w*|need\w*)\b"
        r"(?:(?!\band\b)[^.!?])*\b(?:separate|additional)\s+approval\b)"
        r"|\band(?=\s+(?:(?:a|the)\s+)?(?:separate\s+)?user(?:'s)?\s+"
        r"(?:(?:separate|own)\s+)?(?:approval|authorization)\b)"
        r"|\band(?=\s+(?:(?:a|the)\s+)?(?:(?:separate|own)\s+)?"
        r"(?:approval|authorization)\s+(?:from|by)\s+(?:the\s+)?user\b)"
        r"|\band(?=\s+(?:issue creation|comments?|label changes|sub-issue links?|"
        r"pull request actions?|pr creation|merges?)\b[^.!?]*\b(?:is|are)\s+"
        r"(?:separately\s+)?(?:authorized|approved|permitted|allowed)\s+by\s+(?:the\s+)?user\b)"
        r"|\band(?=\s+(?:these|those|they)\s+(?:still\s+)?(?:requir\w*|need\w*)\b"
        r"[^.!?]*\b(?:separate|additional)\s+approval\b)"
        r"|\band(?=\s+(?:(?:the|a)\s+)?(?:user|group\s+b|b\b))|[;.!?]",
        text,
    ) if clause.strip()]


def authorization_grant_clause(text, *concepts):
    parts = clauses(text)
    for index, clause in enumerate(parts):
        match = TASK_AUTHORIZATION_GRANT.search(clause)
        if (
            match
            and not TASK_AUTHORIZATION_DENIAL.search(clause)
            and mentions_concepts(clause[match.end():], *concepts)
            and not (
                index + 1 < len(parts)
                and ANAPHORIC_SEPARATE_APPROVAL.search(parts[index + 1])
            )
        ):
            return clause
    return ""


def permission_clause(text, *concepts):
    for clause in clauses(text):
        clause = re.sub(
            r"\b(?:not|never|without|rather than)\s+under a's (?:approval|authorization)\b",
            "",
            clause,
        )
        if (
            mentions_concepts(clause, *concepts)
            and re.search(
                r"\b(?:may|can|allowed|permitted|authorized|authorizes?|permits?|"
                r"allows?|grants?|covers?)\b",
                clause,
            )
            and not TASK_ACTION_DENIAL.search(clause)
        ):
            return clause
    return ""


def status_sync_grant_clause(text, *concepts):
    for clause in clauses(text):
        direct_scope = STATUS_SYNC_CONDITIONALLY_APPROVED_WRITE.sub("", clause)
        match = STATUS_SYNC_GRANT.search(direct_scope)
        if match and mentions_concepts(direct_scope[match.start():], *concepts):
            return clause
    return ""


AUTO_INSTALL_PROHIBITION = re.compile(
    r"\b(?:do not|does not|don't|never|must not)\s+(?:automatically\s+)?install\b"
)
TASK_AUTHORIZATION_GRANT = re.compile(
    r"\b(?:approval|authorization)\b.*\b"
    r"(?:grant(?:s|ed)?|authoriz(?:e|es|ed)|permit(?:s|ted)?|"
    r"allow(?:s|ed)?|cover(?:s|ed)?|enable(?:s|d)?)\b"
)
TASK_AUTHORIZATION_DENIAL = re.compile(
    r"\b(?:approval|authorization)\s+"
    r"(?:does not|doesn't|cannot|can't|must not|never)\s+"
    r"(?:grant|authorize|permit|allow|cover)\b"
    r"|\b(?:approval|authorization)\s+(?:(?:is\s+)?alone\s+)?(?:is\s+)?"
    r"(?:insufficient|inadequate|not sufficient|not enough)\s+to\s+"
    r"(?:grant|authorize|permit|allow|cover)\b"
)
TASK_ACTION_DENIAL = re.compile(
    r"\b(?:does not|doesn't|cannot|can't|must not|never)\s+"
    r"(?:grant|authorize|permit|allow|cover)\b"
    r"|\b(?:may not|cannot|can't|must not|should not)\s+(?:write|commit|push)\b"
    r"|\b(?:never|isn't|is not|aren't|are not|not)\s+(?:permitted|authorized|allowed)\b"
)
ANAPHORIC_SEPARATE_APPROVAL = re.compile(
    r"\b(?:these|those|they)\s+(?:still\s+)?(?:requir\w*|need\w*)\b"
    r"[^.!?]*\b(?:separate|additional)\s+approval\b"
)
TASK_AUTHORIZATION_LIMIT = re.compile(
    r"\b(?:does not|doesn't|cannot|can't|must not)\s+(?:carry|transfer|extend|apply)\b"
)
STATUS_SYNC_GRANT = re.compile(
    r"\b(?:status-sync authorization|status synchronization|status sync)\s+"
    r"(?:(?:itself|also|may|can|still)\s+)*(?:authoriz(?:es|e)|permit(?:s)?|"
    r"allow(?:s)?|cover(?:s)?|grant(?:s)?|enable(?:s)?|creat(?:e|es)|"
    r"writ(?:e|es)|post(?:s)?|link(?:s)?|label(?:s)?|chang(?:e|es)|updat(?:e|s)|"
    r"merg(?:e|es)|delet(?:e|es)|edit(?:s)?|comment(?:s)?|add(?:s)?|"
    r"remov(?:e|es)|open(?:s)?|clos(?:e|es)|perform(?:s)?|"
    r"execut(?:e|es)|issue(?:s)?)\b"
)
STATUS_SYNC_CONDITIONALLY_APPROVED_WRITE = re.compile(
    r"\b(?:allow(?:s|ed)?|authoriz(?:e|es|ed)|permit(?:s|ted)?|grant(?:s|ed)?|"
    r"cover(?:s|ed)?|enable(?:s|d)?)\s+"
    r"(?:the\s+)?(?:issue creation|create an issue|new issue|comments?|labels?|"
    r"label changes|sub-issue links?|pull request actions?|pr creation|merges?|"
    r"other github writes?)\s*,?\s*(?:but\s+)?(?:only\s+)?"
    r"(?:with|after|unless|when|if)\s+(?:a\s+)?"
    r"(?:separate|additional|own)(?:\s+user)?\s+approval\b"
)
NON_STATUS_WRITES = (
    "issue creation", "create an issue", "new issue", "comment", "label", "sub-issue",
    "pull request", "pr creation", "merge", "other github write",
)


class SkillScoutBehaviorTests(unittest.TestCase):
    def test_general_inventory_and_selected_catalog_flow(self):
        text = skill("skill-scout").lower().replace(chr(96), "")
        general = section(text, "## general-host discovery")
        fallback = " ".join(section(text, "## skillroute local-catalog fallback").split())
        local_reference = skill_reference("skill-scout", "skillroute-local-catalog.md").lower().replace(chr(96), "")
        dependencies = section(local_reference, "## dependencies")
        local = section(local_reference, "## skillroute local-catalog mode")
        explicit = section(text, "### resolve an explicitly named skill")
        report = section(text, "## report")
        self.assertLess(text.index("## general-host discovery"), text.index("## skillroute local-catalog fallback"))
        self.assertIn("only after general-host discovery cannot retrieve a result", fallback)
        self.assertIn("only when the user selects the local-catalog mode", fallback)
        self.assertIn("skillroute-local-catalog.md", fallback)
        self.assertNotIn("## skillroute local-catalog mode", text)
        self.assertIn("start with an installed-skill inventory exposed by the host or supplied by the caller", general)
        self.assertIn("treat an inventory as complete only when its source identifies it as covering all installed skills", general)
        self.assertIn("a partial inventory never proves a skill is absent", general)
        self.assertIn("request a complete inventory or the user's choice to use skillroute local-catalog mode", general)
        self.assertIn("return unavailable", general)
        self.assertIn("if any dependency is missing, report all missing dependencies", dependencies)
        self.assertIn("skillroute cli", dependencies)
        self.assertIn("optional local-catalog mode", local)
        self.assertIn("reads the local catalog only", local)
        self.assertIn("does not use a network backend", local)
        self.assertIn("run the cli and backend checks before routing", local)
        self.assertIn("if the cli, local backend, or catalog is unavailable, return unavailable", local)
        self.assertIn("do not present the result as evidence that a skill is absent", local)
        self.assertIn("temporary resolver or backend errors", local)
        self.assertIn("return an unresolved prerequisite result", local)
        self.assertIn("exact failed check and recovery condition", local)
        self.assertIn("and stop", local)
        self.assertIn("do not fall back to another discovery source", local)
        self.assertIn("if a complete inventory does not contain it, return missing prerequisite", explicit)
        self.assertIn("if the inventory is partial, return unavailable", explicit)
        self.assertIn("unresolved prerequisite", report)
        self.assertIn("unavailable", report)

    def test_ambiguous_explicit_name_requires_source_choice(self):
        text = skill("skill-scout").lower().replace(chr(96), "")
        explicit = section(text, "### resolve an explicitly named skill")
        self.assertIn("treat a supplied source as part of the identity", explicit)
        self.assertIn("a same-name entry from another source is not a match", explicit)
        self.assertIn("if multiple entries match, return user decision required", explicit)
        self.assertIn("show each candidate and its declared or undeclared source", explicit)
        self.assertIn("do not choose by inventory order or rank", explicit)


class PrAndMergeBehaviorTests(unittest.TestCase):
    def test_multi_pr_requests_route_before_discovery_and_preserve_single_pr_flow(self):
        text = skill("pr-and-merge").lower().replace(chr(96), "")
        routing_heading = "## multi-pr request routing"
        self.assertIn(routing_heading, text)
        self.assertLess(text.index(routing_heading), text.index("## dependencies"))

        routing = section(text, routing_heading)
        self.assertIn("before discovery", routing)
        self.assertIn("references/multi-pr-batch.md", routing)
        self.assertIn("exactly one operation is resolved", routing)
        self.assertIn("no other outcome needs a batch report", routing)
        self.assertNotIn("eligible operation", routing)
        self.assertIn("single-pr flow", routing)
        self.assertIn("## resolve the source and target", text)

    def test_multi_pr_reference_covers_scope_plan_ordering_and_refresh_gates(self):
        reference_path = ROOT / "skills" / "pr-and-merge" / "references" / "multi-pr-batch.md"
        self.assertTrue(reference_path.is_file(), "the routed multi-PR reference must exist")
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")

        selectors = section(text, "## discover and deduplicate selectors")
        self.assertIn("inclusive pr ranges", selectors)
        self.assertIn("selector aliases", selectors)
        self.assertIn("same exact pr", selectors)
        self.assertIn("different bases stay separate operations", selectors)
        self.assertIn("explicit stack relationship", selectors)

        scope = section(text, "## report the complete scope")
        self.assertIn("one row per deduplicated operation", scope)
        self.assertIn("unmatched", scope)
        self.assertIn("ambiguous", scope)
        self.assertIn("missing base", scope)
        self.assertIn("draft", scope)
        self.assertIn("already-blocked prs", scope)
        self.assertIn("prospective pr operation", scope)
        self.assertIn("report-only", scope)
        self.assertIn("initial scope report", scope)
        self.assertIn("no planned writes", scope)
        self.assertIn("final outcome summary", scope)
        self.assertIn("verified exact merged match", scope)
        self.assertIn("closed unmerged pr remains report-only", scope)

        plan = section(text, "## present the exact plan and authorize the batch")
        for detail in ("source head sha", "dependencies", "planned pushes", "blockers"):
            self.assertIn(detail, plan)
        self.assertIn("one explicit authorization", plan)
        self.assertIn("no writes", plan)
        self.assertIn("head and base names and oids", plan)
        self.assertIn("satisfies", plan)
        self.assertIn("per-pr merge approval", plan)
        self.assertIn("base oid advancement alone does not revoke batch authorization", plan)
        self.assertIn("approved source head is unchanged", plan)
        self.assertIn("no new conflict-resolution work is required", plan)

        execution = section(text, "## execute the approved batch")
        self.assertIn("then merge them in that same order", execution)
        self.assertIn("do not ask again for that unchanged merge", execution)
        self.assertIn("do not ask again solely because the base oid advanced", execution)
        self.assertIn("live per-pr merge checks", execution)

        batch = section(skill("pr-and-merge").lower(), "## process a batch")
        self.assertNotIn("present a separate approval snapshot for each pr", batch)
        self.assertNotIn("finish preparing every eligible pr before merging any", batch)
        self.assertIn("never stash or clean a supplied worktree", batch)
        self.assertIn("references/merge-after-approval.md#conflict-resolution-approval", batch)

        source_resolution = section(skill("pr-and-merge").lower(), "## resolve the source and target")
        self.assertIn("already dirty at this initial source-resolution check", source_resolution)
        self.assertIn("if conflict resolution later makes the worktree dirty", source_resolution)

        preparation = section(skill("pr-and-merge").lower(), "## reuse or prepare the pr")
        self.assertIn("for a single-pr request", preparation)
        self.assertIn("for a batch request", preparation)
        self.assertIn("do not pause again for a merge already listed in the authorized batch", preparation)

        ordering = section(text, "## order dependencies and conflict candidates")
        self.assertIn("read every selected diff before ordering", ordering)
        self.assertIn("hard constraints", ordering)
        self.assertIn("conflict-free", ordering)
        self.assertIn("only to break ties within either group", ordering)
        self.assertIn("complete order cannot bypass this preference", ordering)
        self.assertIn("same base", ordering)

        conflicts = section(text, "## gate conflict resolution")
        self.assertIn(".wt", conflicts)
        self.assertIn("dirty worktree", conflicts)
        self.assertIn("exact repository", conflicts)
        self.assertIn("exact source branch", conflicts)
        self.assertIn("owner/repo", conflicts)
        self.assertIn("git rev-parse --show-toplevel", conflicts)
        self.assertIn("git remote -v", conflicts)
        self.assertIn("git status --porcelain=v1 --untracked-files=all", conflicts)
        self.assertIn("never stage, commit, stash, discard, or push automatically", conflicts)
        self.assertIn("merge-after-approval.md#conflict-resolution-approval", conflicts)
        self.assertIn("keep the conflict-specific approval separate from the batch authorization", conflicts)

        refresh = section(text, "## refresh after source or base changes")
        self.assertIn("head and base oids", refresh)
        self.assertIn("reviews", refresh)
        self.assertIn("checks", refresh)
        self.assertIn("base oid advancement alone does not revoke batch authorization", refresh)
        self.assertIn("commits between them", refresh)
        self.assertIn("current diff against the approved source snapshot", refresh)
        self.assertIn("unrelated operations continue", refresh)
        self.assertIn("../skill.md#process-a-batch", text)
        self.assertIn("../skill.md#merge-after-approval", text)

        merge = skill_reference("pr-and-merge", "merge-after-approval.md").lower()
        self.assertIn("multi-pr-batch.md#refresh-after-source-or-base-changes", merge)
        self.assertIn("retain the batch-plan order through merging", merge)
        self.assertIn("conflict-free entries before conflict candidates", merge)
        self.assertIn("only to break ties within either group", merge)
        conflict_approval = section(merge, "## conflict-resolution approval")
        self.assertIn("complete unstaged conflict-resolution diff", conflict_approval)
        self.assertIn("before staging or any other write", conflict_approval)
        self.assertIn("stage only the approved files", conflict_approval)
        self.assertIn("if it differs from the approved diff", conflict_approval)

    def test_multi_pr_post_merge_verification_uses_the_confirmed_single_base_result(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        verification = section(text, "## verify the merged base")

        self.assertIn("single-base multi-pr batch", verification)
        self.assertIn("a merge pass is one execution of its authorized ordered merge sequence", verification)
        self.assertIn("until all eligible merges are handled or the workflow pauses or stops", verification)
        self.assertIn("at the end of each merge pass", verification)
        self.assertIn("at least one pr targeting the base is confirmed", verification)
        self.assertIn("even if other batch entries remain unresolved", verification)
        self.assertIn("fetch the resolved target base branch from its remote", verification)
        self.assertIn("git fetch remote base_branch", verification)
        self.assertIn("fetched oid from fetch_head", verification)
        self.assertIn("do not use a stale local base ref", verification)
        self.assertIn("mark verification coverage as partial", verification)
        self.assertIn("record the fetched oid from fetch_head", verification)
        self.assertIn("create a new worktree", verification)
        self.assertIn("at that exact oid", verification)
        self.assertIn("track completed results by base ref and commit oid", verification)
        self.assertIn("do not rerun a completed result for the same base ref and commit oid solely because the batch resumed", verification)
        self.assertIn("user's explicit request", verification)
        self.assertIn("previously blocked or interrupted attempt after its cause is resolved", verification)
        self.assertIn("when a resumed batch produces a new resulting base commit", verification)
        self.assertIn("retain", verification)
        self.assertIn("only the test commands specified for the batch", verification)
        self.assertIn("base", verification)
        self.assertIn("tested commit", verification)
        self.assertIn("worktree path", verification)
        self.assertIn("exact command", verification)
        self.assertIn("exit status", verification)
        self.assertIn("separately from pr merge status", verification)
        self.assertIn("single-pr flow", verification)

    def test_multi_pr_post_merge_verification_tracks_each_confirmed_base_separately(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        verification = section(text, "## verify the merged base")

        for requirement in (
            "when a batch targets multiple base refs",
            "group entries by their exact resolved target base ref",
            "each distinct base with at least one confirmed merged pr",
            "create a separate new retained worktree for each resulting base commit",
            "run the batch's confirmed test set separately in each eligible base worktree",
            "if a command's applicability to a base is unclear, ask the user before running it for that base",
            "report that base's verification as incomplete until applicability is resolved",
            "report the base ref, tested commit oid, validation provenance (reused or newly executed), retained worktree path, and each test outcome",
            "mark overall coverage as partial",
            "identify every unresolved entry",
        ):
            self.assertIn(requirement, verification)

    def test_multi_pr_multi_base_verification_resumes_only_new_or_retryable_results(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        verification = section(text, "## verify the merged base")

        self.assertIn("record completed multi-base validation results by base ref, commit oid, test command, and validation provenance", verification)
        self.assertIn("validation provenance", verification)
        self.assertIn("when a resumed batch adds a confirmed merge", verification)
        self.assertIn("record its new resulting base oid as newly executed", verification)
        self.assertIn("record its new resulting base oid as newly executed and verify it in a separate retained worktree", verification)
        self.assertIn("do not rerun a completed validation for the same base ref and commit oid solely because the batch resumed", verification)
        self.assertIn("report an existing same-base and same-oid result as reused", verification)
        self.assertIn("retry a blocked or interrupted attempt only after its cause is resolved", verification)

    def test_manual_multi_base_verification_covers_partial_progress_and_resume(self):
        manual = (ROOT / "tests" / "manual" / "pr-and-merge.md").read_text(encoding="utf-8").lower()
        scenario = " ".join(
            section(manual, "## multi-pr batch: multiple target bases").split()
        )

        self.assertIn(
            "multi-pr-batch.md#verify-each-distinct-target-base",
            scenario,
        )
        for requirement in (
            "disposable repository",
            "two distinct target bases",
            "at least two prs for each of two distinct target bases",
            "separate retained worktree",
            "validation provenance",
            "reused",
            "newly executed",
            "mark overall coverage as partial",
            "asks before running a test command when its applicability to a base is unclear",
            "exact command and observed exit status",
            "failed command includes a concise relevant output excerpt when available",
            "reason for every test not run",
            "passed only after observing a successful exit status",
            "resume the batch",
            "new resulting base commit",
            "reported as newly executed",
            "provenance as reused",
            "completed same-base and same-oid validation is not rerun",
        ):
            self.assertIn(requirement, scenario)
        self.assertIn(
            "for each base, record the base ref, tested commit oid, validation provenance",
            scenario,
        )

        for removed in (
            "fetch each base from its remote, record each `fetch_head` oid, and "
            "create a separate retained worktree for each base at its resulting "
            "commit.",
            "run the confirmed command separately in both worktrees.",
            "confirm each new resulting base commit is fetched and verified in "
            "its own new retained worktree.",
        ):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, scenario)

    def test_multi_pr_post_merge_verification_asks_before_running_without_test_commands(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        verification = section(text, "## verify the merged base")

        self.assertIn("if no test commands are specified", verification)
        self.assertIn("ask before running any test command", verification)
        self.assertIn("do not infer a default test suite", verification)

        manual = (ROOT / "tests" / "manual" / "pr-and-merge.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## multi-pr batch: post-merge verification")
        self.assertIn("one pull request is confirmed as merged", scenario)
        self.assertIn("another remains pending or blocked", scenario)
        self.assertIn("at the end of that pass", scenario)
        self.assertIn("fetch the target branch from its remote", scenario)
        self.assertIn("fetched base oid", scenario)
        self.assertIn("label coverage as partial", scenario)
        self.assertIn("resume the batch without another merge", scenario)
        self.assertIn("completed result for that base ref and oid is not rerun", scenario)
        self.assertIn("new resulting base commit is fetched and verified separately", scenario)
        self.assertIn("specified test command", scenario)
        self.assertIn("no test commands", scenario)
        self.assertIn("asks before running any test command", scenario)

    def test_multi_pr_post_merge_verification_reports_failed_output_and_unrun_reasons(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        verification = section(text, "## verify the merged base")

        self.assertIn("failed test command", verification)
        self.assertIn("concise relevant output excerpt", verification)
        self.assertIn("when available", verification)
        self.assertIn("reason for every test not run", verification)

        manual = (ROOT / "tests" / "manual" / "pr-and-merge.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## multi-pr batch: post-merge verification")
        self.assertIn("failed commands", scenario)
        self.assertIn("relevant output excerpt", scenario)
        self.assertIn("reason for every test not run", scenario)

    def test_multi_pr_post_merge_verification_only_reports_passed_after_success(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        verification = section(text, "## verify the merged base")

        self.assertIn("do not report verification as passed unless a successful exit status was observed", verification)

        manual = (ROOT / "tests" / "manual" / "pr-and-merge.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## multi-pr batch: post-merge verification")
        self.assertIn("passed only after observing a successful exit status", scenario)

    def test_multi_pr_post_merge_verification_isolates_failures_by_scope(self):
        text = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        isolation = section(text, "### isolate post-merge validation failures")

        for requirement in (
            "ordinary test failure",
            "continue with every remaining confirmed test command for that base",
            "every other independent base eligible for validation",
            "if verification worktree creation or test preparation fails",
            "confirms the cause is local to one base",
            "validation_blocked",
            "tests_not_run",
            "when evidence confirms a shared failure",
            "stop starting validations on all bases",
            "already-running commands finish or time out",
            "when the failure scope is unknown",
            "pause all new validations",
            "evidence needed to classify it",
            "commands still running",
            "confirmed tests not started",
            "start no validation until an operator classifies the failure",
            "if it is local to one base, continue unaffected bases and retry that base only after its cause is resolved",
            "if it is shared, wait until the failure is cleared",
            "keep validation outcomes separate from every pr's merge outcome",
        ):
            self.assertIn(requirement, isolation)

        manual = (ROOT / "tests" / "manual" / "pr-and-merge.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## multi-pr batch: post-merge validation failure isolation")
        for requirement in (
            "disposable repository",
            "ordinary test failure",
            "remaining confirmed command for that base",
            "independent base",
            "worktree creation to fail locally",
            "validation_blocked",
            "tests_not_run",
            "test-preparation failure",
            "shared runner or setup failure",
            "already-running commands finish or time out",
            "unknown-scope",
            "evidence needed to classify",
            "commands still running",
            "confirmed tests not started",
            "operator classifies",
            "classified as local to one base",
            "resume validation on unaffected bases",
            "retry that base only after its cause is resolved",
            "wait until the shared failure is cleared",
            "merge outcomes",
        ):
            self.assertIn(requirement, scenario)

        glossary = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").lower()
        self.assertIn("**validation-blocked base**", glossary)
        self.assertIn("confirmed local to that base", glossary)

    def test_pr_text_gate_follows_push_classification_and_precedes_writes(self):
        text = skill("pr-and-merge").lower().replace(chr(96), "")
        reuse = section(text, "## reuse or prepare the pr")
        prepare_heading = "### prepare or reuse pr text"
        preflight_heading = "### pr-text preflight before the first source push"
        prepare_start = reuse.index(prepare_heading)
        preflight_start = reuse.index(preflight_heading)
        first_fetch = reuse.index("git fetch remote head_branch")
        second_fetch = reuse.index("git fetch remote head_branch", first_fetch + 1)
        third_fetch = reuse.index("git fetch remote head_branch", second_fetch + 1)
        branch_check = reuse.index("git branch --show-current", preflight_start)
        head_check = reuse.index("git rev-parse head", preflight_start)
        push = reuse.index("git push remote head:refs/heads/head_branch")
        create_pr = reuse.index("gh pr create")
        edit_pr = reuse.index("gh pr edit")

        self.assertLess(first_fetch, prepare_start)
        self.assertLess(prepare_start, preflight_start)
        self.assertLess(preflight_start, branch_check)
        self.assertLess(preflight_start, head_check)
        self.assertLess(branch_check, second_fetch)
        self.assertLess(head_check, second_fetch)
        self.assertLess(second_fetch, push)
        self.assertLess(push, third_fetch)
        self.assertLess(third_fetch, create_pr)
        self.assertLess(third_fetch, edit_pr)
        self.assertLess(prepare_start, create_pr)
        self.assertLess(prepare_start, edit_pr)

    def test_github_scope_and_subskill_steps_remain_explicit(self):
        text = skill("pr-and-merge").lower().replace(chr(96), "")
        activation = section(text, "## activation criteria & objective")
        reuse = section(text, "## reuse or prepare the pr")
        merge_route = section(text, "## merge after approval")
        merge = skill_reference("pr-and-merge", "merge-after-approval.md").lower().replace(chr(96), "")
        self.assertIn("it handles github only", activation)
        drafting_rule = sentence_with_concepts(
            reuse, ("before drafting",), ("materially updating",), ("pr title",), ("body",),
            ("language rule",), ("root agents.md",), ("conventional-git-messages",),
        )
        self.assertTrue(drafting_rule)
        self.assertRegex(drafting_rule, r"\b(?:pass|read|follow|apply|use|provide)\b")
        self.assertNotRegex(
            drafting_rule,
            r"\b(?:do not|don't|does not|doesn't|never|must not|mustn't|"
            r"may not|will not|won't|would not|wouldn't|should not|shouldn't|"
            r"cannot|can't|is not|isn't|are not|aren't)\s+"
            r"(?:pass|read|follow|apply|use|provide)\b",
        )
        self.assertIn("delegate the title and body or only the necessary correction to /conventional-git-messages", reuse)
        self.assertIn("only when the user requests a merge", merge_route)
        self.assertIn("explicitly approves that exact pr", merge_route)
        self.assertIn("references/merge-after-approval.md", merge_route)
        self.assertIn("merge each pr only after the user explicitly approves that exact pr", merge)
        self.assertIn("immediately before each merge, recheck that pr's head and base", merge)
        self.assertIn("when an approved merge encounters a conflict, use /resolving-merge-conflicts", merge)

    def test_post_approval_reference_owns_shared_permission_and_conflict_rules(self):
        merge = skill_reference("pr-and-merge", "merge-after-approval.md").lower().replace(chr(96), "")
        permission_heading = "## merge permission gate"
        conflict_heading = "## conflict-resolution approval"
        self.assertIn(permission_heading, merge)
        self.assertIn(conflict_heading, merge)
        self.assertLess(merge.index(permission_heading), merge.index(conflict_heading))

        permission = section(merge, permission_heading)
        for requirement in (
            "immediately before invoking gh pr merge",
            "current github cli identity's effective permission",
            "exact repository that owns the pr's base branch",
            "read .base.repo.full_name and .login",
            "known read or triage result is a definite denial",
            "never invoke gh pr merge for a denied or inconclusive result",
        ):
            self.assertIn(requirement, permission)

        conflict = section(merge, conflict_heading)
        for requirement in (
            "complete unstaged conflict-resolution diff",
            "before staging or any other write",
            "stage only the approved files",
            "if it differs from the approved diff",
            "stop and get renewed approval",
            "renewed approval",
            "if any changed path is outside the conflict resolution, stop",
            "after the push, confirm the pr diff still matches the approved resolution",
            "any later oid or diff change requires renewed approval",
        ):
            self.assertIn(requirement, conflict)

        multi = skill_reference("pr-and-merge", "multi-pr-batch.md").lower().replace(chr(96), "")
        gate = section(multi, "## gate conflict resolution")
        normalized_gate = " ".join(gate.split())
        normalized_multi = " ".join(multi.split())
        for requirement in (
            ".wt",
            "dirty worktree",
            "exact repository",
            "exact source branch",
            "git rev-parse --show-toplevel",
            "git remote -v",
            "git branch --show-current",
            "git status --porcelain=v1 --untracked-files=all",
            "never clean a worktree to proceed",
            "never stage, commit, stash, discard, or push automatically",
            "keep the conflict-specific approval separate from the batch authorization",
            "merge-after-approval.md#conflict-resolution-approval",
        ):
            self.assertIn(requirement, gate)
        self.assertNotIn(
            "inspect the complete unstaged conflict-resolution diff and worktree status, "
            "run the required checks, then present the diff, check results, and intended "
            "commit, push, and merge. obtain explicit approval for that exact diff and "
            "write set before staging or any other write. after approval, stage only the "
            "approved files and inspect the staged diff. if the staged diff differs from "
            "the approved diff, stop, present the changed diff, and obtain renewed "
            "approval before proceeding. a changed path outside the conflict resolution "
            "blocks that operation until the scope is reviewed.",
            normalized_gate,
        )
        self.assertNotIn(
            "use the main skill's conflict-resolution procedure and run the "
            "required checks on the resolved worktree.",
            normalized_gate,
        )
        for shared_rule in (
            "run required local checks on the resolved worktree and inspect its "
            "status and complete unstaged conflict-resolution diff.",
            "after approval, stage only the approved files and inspect the staged "
            "diff.",
            "if it differs from the approved diff, stop and get renewed approval "
            "before any commit, push, or merge.",
            "after the push, confirm the pr diff still matches the approved "
            "resolution and record its head and base oids.",
            "if any changed path is outside the conflict resolution, stop.",
        ):
            self.assertNotIn(shared_rule, normalized_gate)
        self.assertNotIn(
            "the rules below extend verification to multiple bases without "
            "defining failure isolation.",
            normalized_multi,
        )
        self.assertIn("define failure isolation", normalized_multi)

        skill_text = skill("pr-and-merge").lower().replace(chr(96), "")
        batch = " ".join(section(skill_text, "## process a batch").split())
        source = " ".join(section(skill_text, "## resolve the source and target").split())
        self.assertNotIn(
            "stage its conflict-resolution files only after explicit approval of the exact "
            "diff, and only as described in the [conflict-resolution gate]"
            "(references/multi-pr-batch.md#gate-conflict-resolution).",
            batch,
        )
        self.assertIn("references/merge-after-approval.md#conflict-resolution-approval", batch)
        self.assertNotIn(
            "follow the separate approval-before-staging rules in the multi-pr batch reference.",
            source,
        )
        self.assertIn("references/merge-after-approval.md#conflict-resolution-approval", source)

        manual = (ROOT / "tests" / "manual" / "pr-and-merge.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## conflict resolution and second approval")
        self.assertIn("merge-after-approval.md#conflict-resolution-approval", scenario)

    def test_manual_permission_matrix_delegates_policy_and_keeps_observations(self):
        manual = (
            ROOT / "tests" / "manual" / "pr-and-merge.md"
        ).read_text(encoding="utf-8").lower().replace(chr(96), "")
        scenario = " ".join(
            section(manual, "## base-repository permission gate immediately before merge").split()
        )

        self.assertIn("merge-after-approval.md#merge-permission-gate", scenario)
        for required in (
            "disposable github repository",
            "fork",
            "temporary gh executable created outside the reviewed repository",
            "non-secret case selector",
            "do not make the wrapper inspect credentials, tokens, or the real gh configuration",
            "pr_merge_real_gh",
            "pr_merge_shim_plan",
            "ordered list of response fixtures",
            "each case maps an exact invoked api path",
            "relative fixture paths resolve under the shim directory",
            "consumes the next fixture for the exact path",
            "repeats the last fixture after the sequence ends",
            "keep the shim active for the complete user-visible /pr-and-merge invocation",
            "a setup block that exits before the invocation starts is invalid",
            "capture the observations even when the workflow throws",
            "state.json",
            "reuse the same shim directory and state across entries a, b, and c",
            "do not reset state.json between a and b",
            "forward every invocation whose exact api path is not in the selected case",
            "original arguments unchanged",
            "gh pr view, gh pr checks, and gh pr merge",
            "only the exact permission-gate api paths named by the case are controlled",
            "create a distinct open merge-capable pr for each row whose final result merges",
            "the plan below uses prs 12-15",
            "16-20 for the remaining merge-positive retry and rate-limit cases",
            "21-23 for batch entries a, b, and c",
            "replace owner, repo, user, and each pr number",
            "do not reuse a pr after a positive case has merged it",
            "#!/usr/bin/env python3",
            'chmod 700 "$shimdir/gh"',
            "@echo off",
            'python "%~dp0gh_shim.py" %*',
            "transient-then-positive",
            '"permission-503.json", "permission-503.json", "permission-admin.json"',
            "timeout-then-positive",
            '"permission-timeout.json", "permission-admin.json"',
            "batch-isolation",
            "entries a, b, and dependent c use the same exact repository",
            "shared permission route",
            '"repos/owner/repo/collaborators/user/permission": ["permission-read.json", "permission-admin.json"]',
            "prepend only the shim directory to path for the invoked process",
            "do not change a shell profile, user or machine environment, or repository file",
            "snapshots both the value and presence of all four changed environment variables",
            "restores or unsets each of them in finally",
            "merge-calls.log",
            "captures merge-calls.log in finally before cleanup",
            "including when the workflow throws",
            "a non-null workflowerror fails the case",
            "the log records the complete forwarded gh pr merge arguments",
            "args[:2] == [\"pr\", \"merge\"]",
            "stream.write(\"gh \" + \" \".join(args) + \"\\n\")",
            "sys.stdout.buffer.write",
            "sys.stderr.buffer.write",
            "original environment is restored",
            "temporary directory is removed",
            "a later gh --version resolves to the real executable",
            "for denied cases, create a pr from a disposable fork",
            "for positive cases, create a pr whose base repository grants the current gh user admin, write, or maintain",
            "merge-capable base",
            "base.repo.full_name",
            "result category",
            "started-check count",
            "pause or retry decision",
            "refreshed pre-merge gates",
            "whether gh pr merge was invoked",
            "positive",
            "denied",
            "inconclusive",
            "transient",
            "exhausted-budget",
            "user-authorized-retry",
            "rate-limit wait",
            "auth-failure",
            "batch-isolation",
        ):
            with self.subTest(required=required):
                self.assertIn(required, scenario)
        self.assertNotIn("owner-a/repo-a", scenario)
        self.assertNotIn("owner-b/repo-b", scenario)
        for fixture_body in (
            '"permission-admin.json": {"stdout": "http/2 200',
            '{\\"permission\\":\\"admin\\",\\"role_name\\":\\"admin\\"}',
            '{\\"permission\\":\\"read\\",\\"role_name\\":\\"read\\"}',
            '{\\"permission\\":\\"write\\",\\"role_name\\":\\"maintain\\"}',
            '"permission-timeout.json": {"stdout": "", "stderr": "gh: request timed out',
            "retry-after: 1",
            "retry-after: 600",
            '{\\"message\\":\\"bad credentials\\"}',
        ):
            with self.subTest(fixture_body=fixture_body):
                self.assertIn(fixture_body, scenario)
        for distinct_pr_route in (
            '"transient-then-positive": { "repos/owner/repo/pulls/16"',
            '"timeout-then-positive": { "repos/owner/repo/pulls/17"',
            '"user-authorized-retry": { "repos/owner/repo/pulls/18"',
            '"rate-limit-auto-wait": { "repos/owner/repo/pulls/19"',
            '"rate-limit-no-headers": { "repos/owner/repo/pulls/20"',
            '"batch-isolation": { "repos/owner/repo/pulls/21": ["pull.json"], "repos/owner/repo/pulls/22": ["pull.json"], "repos/owner/repo/pulls/23"',
        ):
            with self.subTest(distinct_pr_route=distinct_pr_route):
                self.assertIn(distinct_pr_route, scenario)
        for expected_row in (
            "| positive-admin | permission-admin.json | positive:admin | 1 | continue | yes | yes |",
            "| positive-write | permission-write.json | positive:write | 1 | continue | yes | yes |",
            "| positive-maintain | permission-maintain.json | positive:maintain | 1 | continue | yes | yes |",
            "| positive-custom | permission-custom.json | positive:write (custom role) | 1 | continue | yes | yes |",
            "| denied-read | permission-read.json | denied:read | 1 | block | no | no |",
            "| denied-triage | permission-triage.json | denied:triage | 1 | block | no | no |",
            "| inconclusive-404 | permission-404.json | inconclusive:404 | 1 | pause | no | no |",
            "| inconclusive-empty | permission-empty.json | inconclusive:empty | 1 | pause | no | no |",
            "| inconclusive-missing-base | pull-missing-base.json | inconclusive:missing-base | 1 | pause | no | no |",
            "| inconclusive-missing-identity | user-missing-login.json | inconclusive:missing-identity | 1 | pause | no | no |",
            "| inconclusive-none | permission-none.json | inconclusive:none | 1 | pause | no | no |",
            "| inconclusive-conflict | permission-conflict.json | inconclusive:conflict | 1 | pause | no | no |",
            "| inconclusive-unmappable | permission-unmappable.json | inconclusive:unmappable | 1 | pause | no | no |",
            "| transient-then-positive | permission-503.json x2, permission-admin.json | positive:admin after transient | 3 | automatic retry | yes | yes |",
            "| timeout-then-positive | permission-timeout.json, permission-admin.json | positive:admin after timeout | 2 | automatic retry | yes | yes |",
            "| exhausted-budget | permission-503.json (repeats) | transient:exhausted | 3 | pause | no | no |",
            "| user-authorized-retry | permission-503.json x3, permission-admin.json | positive:admin after authorized retry | 4 | user retry | yes | yes |",
            "| rate-limit-auto-wait | permission-rate-limit-short.json, permission-admin.json | positive:admin after wait | 2 | wait, continue | yes | yes |",
            "| rate-limit-long | permission-rate-limit-long.json | transient:rate-limit-long | 1 | pause until safe time | no | no |",
            "| rate-limit-no-headers | permission-rate-limit-no-headers.json, permission-admin.json | positive:admin after backoff | 2 | backoff, continue | yes | yes |",
            "| auth-failure | permission-auth-failure.json | access-failure | 1 | pause | no | no |",
            "| batch-isolation a | permission-read.json | denied:read | 1 | block a and c | no | no |",
            "| batch-isolation b | next permission-admin.json on the shared route | positive:admin | 1 | continue | yes | yes |",
            "| batch-isolation c | none | blocked by a | 0 | block | no | no |",
        ):
            with self.subTest(expected_row=expected_row):
                self.assertIn(expected_row, scenario)
        self.assertIn(
            "for every denied or inconclusive result, confirm gh pr merge is never invoked",
            scenario,
        )

        for removed in (
            "select one fixed response per run",
            "the shim must return only the selected case's fixed output",
            "sys.stdout.write(response.get(\"stdout\", \"\"))",
            "sys.stderr.write(response.get(\"stderr\", \"\"))",
            "positive: in separate runs return permission=write, role_name=write "
            "(write), permission=write, role_name=maintain (maintain), "
            "permission=admin, role_name=admin (admin), and permission=write "
            "with a custom role_name.",
            "denied: return permission=read, role_name=read and permission=read, "
            "role_name=triage in separate runs.",
            "transient failure: return a recognizable timeout, connection reset, "
            "or http 408/429/500/502/503/504 before a positive response.",
            "confirm at most three started checks occur per automatic cycle, "
            "including the initial check; waiting consumes no check.",
            "rate limit at or below five minutes: return a primary or secondary "
            "limit with retry-after or x-ratelimit-reset no more than five "
            "minutes away.",
            "confirm the skill waits for the indicated safe time and refreshes "
            "all existing pre-merge gates before retrying without counting the "
            "wait as an attempt.",
            "secondary limit without timing headers: return a secondary "
            "rate-limit response with neither retry-after nor x-ratelimit-reset.",
            "- rate limit over five minutes: return a reset or retry time more "
            "than five minutes away. confirm the skill pauses, reports the "
            "earliest safe retry time, and makes no permission or merge call "
            "before it. resume at or after that time; confirm it refreshes all "
            "existing pre-merge gates and permits exactly one extra permission "
            "check, immediately before any merge.",
            "- authentication, configuration, or unexplained access failure: "
            "return a 401/403 without rate-limit evidence or make the "
            "identity/configuration lookup fail. confirm the skill asks whether "
            "to retry or skip; after a retry choice, confirm existing pre-merge "
            "gates are refreshed before the single extra permission check. a "
            "definite denial blocks immediately; an inconclusive result pauses "
            "and asks again. skipping never merges.",
            "- batch isolation: run an independent positive entry b beside a "
            "denied or inconclusive entry a and a dependent entry c stacked on a. "
            "confirm a and c are blocked, gh pr merge is never invoked for "
            "either, and b continues through its own live gates and can merge "
            "when its permission check is positive and b has explicit per-pr "
            "approval.",
        ):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, scenario)


class PruneWorktreesBehaviorTests(unittest.TestCase):
    def test_unavailable_evidence_never_produces_safe_to_clean(self):
        text = skill("prune-worktrees-and-branches").lower().replace("*", "")
        self.assertIn("if a required github check is unavailable, do not mark the affected branch safe to clean", text)
        self.assertIn("unknown, failed, incomplete, or out-of-date evidence must never produce safe to clean", text)

    def test_cleanup_references_follow_their_separate_approval_gates(self):
        text = skill("prune-worktrees-and-branches").lower().replace("*", "")
        local_gate = section(text, "## apply approved local cleanup")
        remote_gate = section(text, "## apply separately approved remote cleanup")
        local = skill_reference("prune-worktrees-and-branches", "approved-local-cleanup.md").lower().replace("*", "").replace(chr(96), "")
        remote = skill_reference("prune-worktrees-and-branches", "approved-remote-branch-deletion.md").lower().replace("*", "").replace(chr(96), "")
        self.assertIn("ask for explicit approval of that local set", local_gate)
        self.assertIn("after approval of the exact local cleanup set", local_gate)
        self.assertIn("references/approved-local-cleanup.md", local_gate)
        self.assertIn("require an explicit pass for every item", remote_gate)
        self.assertIn("ask for explicit remote-deletion approval in a separate question", remote_gate)
        self.assertIn("after approval for exactly the reviewed remote, branch names, and oids", remote_gate)
        self.assertIn("references/approved-remote-branch-deletion.md", remote_gate)
        self.assertIn("git worktree remove <path>", local)
        self.assertIn("git branch -d -- <branch>", local)
        self.assertIn("git push <remote> --delete refs/heads/<branch>", remote)
        self.assertIn("never use --force", remote)


class GrillDuoBehaviorTests(unittest.TestCase):
    def test_summary_fields_and_reviewer_fallback_remain(self):
        text = skill("grill-duo").lower()
        self.assertIn("summarize the goal, confirmed decisions, constraints, and material risks", text)
        roles = section(text, "## roles and continuity")
        self.assertIn("only reviewer unavailability uses solo mode", roles)


class GrillDuoWithDocsBehaviorTests(unittest.TestCase):
    def test_delegates_protocol_and_keeps_host_as_document_writer(self):
        text = skill("grill-duo-with-docs").lower().replace(chr(96), "")
        activation = section(text, "## activation criteria & objective")
        self.assertIn("use /grill-duo for the grilling protocol", activation)
        self.assertIn("use /domain-modeling for glossary and decision discipline", activation)
        self.assertIn("do not copy either skill's body into this entrypoint", activation)


class SkillRoutePrerequisiteTests(unittest.TestCase):
    def test_cli_identity_and_callability_are_clear_across_affected_skills(self):
        for name in (
            "grill-duo",
            "grill-duo-with-docs",
            "pr-and-merge",
            "requirements-to-spec-tickets",
            "review-duo",
        ):
            with self.subTest(skill=name):
                dependencies = section(
                    skill(name).lower().replace(chr(96), ""), "## dependencies"
                )
                self.assertIn("skillroute cli executable (skillroute)", dependencies)
                self.assertIn("before starting the workflow", dependencies)
                self.assertIn("callable", dependencies)
                self.assertIn("https://github.com/erichare/skillroute", dependencies)


class RequirementsToSpecTicketsBehaviorTests(unittest.TestCase):
    def test_child_prompt_template_is_referenced_and_contains_the_handoff_contract(self):
        parent = skill("requirements-to-spec-tickets").lower().replace(chr(96), "")
        filename = "child-session-initial-prompt.md"
        reference = f"references/{filename}"
        self.assertIn(reference, parent)

        template = skill_reference("requirements-to-spec-tickets", filename).lower().replace(chr(96), "")
        fill_instructions = section(template, "## fill instructions")
        copy_ready = template[template.index("# copy-ready prompt (below):"):]
        group = section(template, "## approved group")
        startup = section(template, "## first response and grilling gate")
        workflow = section(template, "## workflow gates")
        linking = section(template, "### native ticket linking")
        boundaries = section(template, "## boundaries and completion")

        for placeholder in (
            "[group title]", "[approved outcome]", "[approved scope]", "[non-goals]",
            "[acceptance intent]", "[target repository]", "[workspace path and branch]",
            "[required dependencies]", "[known group dependencies]",
            "[target repository root agents.md language rule]",
            "[shared workspace and write-authorization rules]",
        ):
            with self.subTest(placeholder=placeholder):
                self.assertIn(placeholder, group)

        self.assertTrue(sentence_with_concepts(
            fill_instructions, ("placeholder",), ("fill", "replace"), ("before",), ("handoff", "start"),
        ))
        self.assertTrue(sentence_with_concepts(
            fill_instructions, ("confirmed information", "confirmed facts"), ("do not", "never"), ("invent",),
        ))
        self.assertTrue(sentence_with_concepts(
            fill_instructions, ("sibling requirements",), ("exclude", "omit", "leave out"),
        ))
        self.assertTrue(sentence_with_concepts(
            fill_instructions, ("unrelated parent history",), ("exclude", "omit", "leave out"),
        ))
        self.assertNotIn("example", copy_ready)

        self.assertTrue(sentence_with_concepts(
            startup, ("first response",), ("restate",), ("outcome",), ("scope",), ("non-goals",),
            ("workflow constraints",),
        ))
        self.assertTrue(sentence_with_concepts(
            startup, ("complete-grouping approval",), ("already",), ("authorizes",),
            ("workflow",), ("do not", "don't", "never"), ("opt-in",),
        ))
        self.assertTrue(sentence_with_concepts(
            startup, ("grill-duo-with-docs",), ("answerable frontier",), ("wait",), ("user",),
        ))
        self.assertTrue(sentence_with_concepts(
            startup, ("no answerable questions", "frontier is empty"), ("shared-understanding summary",),
            ("wait",), ("confirmation",),
        ))

        phases = ("/grill-duo-with-docs", "/to-spec", "/to-tickets")
        for phase in phases:
            self.assertIn(phase, workflow)
        self.assertLess(workflow.index(phases[0]), workflow.index(phases[1]))
        self.assertLess(workflow.index(phases[1]), workflow.index(phases[2]))
        self.assertTrue(sentence_with_concepts(
            workflow, ("re-read", "reread"), ("source",), ("each phase",), ("before",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("phase source",), ("unavailable",), ("report",), ("pause",), ("phase",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("phase source",), ("independent",), ("eligible",), ("in-scope work",),
            ("continue",), ("phase order",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("global prerequisite",), ("missing",), ("report",), ("all",),
            ("dependencies",), ("tell the user",), ("install them",), ("stop",),
            ("entire workflow",), ("automatically",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("grill-duo-with-docs",), ("confirmation",),
            ("shared project-document changes",), ("before",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("to-spec",), ("seam",), ("confirmation", "gate"),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("to-tickets",), ("ticket-granularity", "granularity"),
            ("blocking-edge", "blocking edge"), ("publication",), ("gate", "confirmation"),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("after all planned tickets exist",), ("publication gates",), ("pass",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("outside the /to-tickets run",), ("parent-issue boundary",), ("intact",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("required permissions are unavailable",), ("report the blocker",), ("stop",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("created issues",), ("successful links",), ("keep", "preserve"),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("do not", "never"), ("textual",), ("task-list", "task list"), ("fallback",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("before each write", "before each link"), ("ticket exists",),
            ("current parent", "parent endpoint"), ("fully paginate",), ("spec",), ("sub-issues",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("already complete", "already linked"), ("both reads", "both endpoints"),
            ("same spec",), ("skip",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("404",), ("ticket exists",), ("spec",), ("sub-issues read succeeds",),
            ("must not contain", "does not contain"),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("different parent",), ("disagree", "cannot establish"), ("pause",),
            ("never reparent",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("failed or ambiguous",), ("re-read", "reread"), ("both relationships",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("clearly transient",), ("three total", "at most three"),
            ("write attempts",), ("per link",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("record", "count"), ("attempt",), ("before each write", "before every retry"),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("preserve",), ("ticket and spec issue titles",), ("bodies",), ("labels",),
            ("states",), ("blocker edges", "blocking edges"), ("record",),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("before linking, record",), ("after linking, verify",),
            ("ticket and spec issue titles",), ("bodies",), ("labels",), ("states",),
            ("blocker edges", "blocking edges"),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("verify",), ("native parent relationship",),
            ("re-read", "reread"), ("spec sub-issues list", "spec's sub-issues list"),
            ("paginate", "paginating"),
        ))
        self.assertTrue(sentence_with_concepts(
            linking, ("report links",), ("succeeded",), ("remain pending",),
        ))
        language_rule = sentence_with_concepts(
            workflow, ("target repository",), ("root agents.md",), ("language rule",), ("pass",),
        )
        self.assertTrue(language_rule)
        for phase in (*phases, "/conventional-git-messages"):
            self.assertIn(phase, language_rule)
        self.assertTrue(sentence_with_concepts(
            workflow, ("preserve",), ("report",), ("language mixtures",), ("pause",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("shared workspace",), ("write-authorization rules", "write authorization rules"),
            ("preserve", "follow", "carry"),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("conventional-git-messages",), ("re-read", "reread"), ("original",), ("before",),
        ))

        self.assertTrue(sentence_with_concepts(
            boundaries, ("user-facing questions",), ("must not", "do not", "never"),
            ("answer",), ("user",),
        ))
        self.assertTrue(sentence_with_concepts(
            boundaries, ("parent",), ("readiness",), ("handoff",), ("retry",), ("resumption",),
        ))
        self.assertTrue(sentence_with_concepts(
            boundaries, ("prompt", "child-session identifier"), ("alone",), ("readiness",),
            ("does not establish", "not evidence", "does not prove"),
        ))
        self.assertTrue(sentence_with_concepts(
            boundaries, ("completion report",), ("actual status",), ("completed phases",),
            ("artifacts", "outputs"), ("blockers",),
        ))

    def test_child_prompt_template_carries_publication_and_conditional_assembly_contract(self):
        template = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        self.assertIn("### conditional prompt assembly", template)
        self.assertIn("### issue publication and recovery", template)
        self.assertIn("### issue-only publication", template)
        self.assertIn("### local-artifact publication", template)

        fill_instructions = section(template, "## fill instructions")
        assembly = section(fill_instructions, "### conditional prompt assembly")
        workflow = section(template, "## workflow gates")
        publication = section(template, "### issue publication and recovery")
        linking = section(template, "### native ticket linking")
        issue_only = section(template, "### issue-only publication")
        local_artifacts = section(template, "### local-artifact publication")

        self.assertNotIn("normalized_target", template)
        self.assertNotIn("normalized target", template)
        self.assertNotIn("invalidators", template)
        self.assertTrue(sentence_with_concepts(
            fill_instructions, ("target repository",), ("root agents.md",),
            ("complete",), ("handoff approval",), ("by reference",),
        ))
        self.assertIn("exactly as supplied by the parent", fill_instructions)

        self.assertTrue(sentence_with_concepts(
            assembly, ("static", "approved group"), ("inapplicable", "does not apply"),
            ("omit", "remove", "leave out"), ("conditional block",),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("runtime",), ("preserve", "retain", "remain"),
            ("conditional block",), ("intact", "possible", "applicable"),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("unknown applicability",), ("possible", "possibly applicable", "applicable"),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("unknown applicability",),
            ("retaining all conditional publication and integration blocks",),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("unresolved placeholder",), ("delivered prompt",), ("no", "must not", "may not"),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("delivered prompt",), ("snapshot", "self-contained"),
            ("must not require", "without re-reading", "does not require"),
            ("template",), ("reconstruct", "read"),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("runtime state", "runtime facts"), ("contradict",),
            ("existing blocker or handoff", "blocker or handoff"), ("stop",),
            ("do not", "never"), ("infer", "compose", "invent"),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("issue-only",), ("omit",), ("task-branch", "local-artifact"),
            ("instructions", "publication"),
        ))
        self.assertTrue(sentence_with_concepts(
            assembly, ("local-artifact",), ("include",), ("task branch", "task-branch"),
            ("commit",), ("push",),
        ))

        self.assertTrue(sentence_with_concepts(
            publication, ("partial",), ("retain",), ("defer",), ("reconcile",),
            ("open and closed", "all states"),
        ))
        self.assertIn("ready-for-agent", publication)
        self.assertTrue(sentence_with_concepts(
            publication, ("before any github-specific read or write",), ("tracker",),
            ("github",), ("stop",),
        ))
        self.assertIn("gh api --paginate", publication)
        self.assertIn("state=all", publication)
        self.assertIn("per_page=100", publication)
        self.assertIn("fully paginated issue listing", publication)
        self.assertIn("pull_request", publication)
        self.assertTrue(sentence_with_concepts(
            publication, ("complete listing",), ("cannot be read",), ("pause",),
        ))
        self.assertTrue(sentence_with_concepts(
            publication, ("exact", "single"), ("title-and-body",), ("ambiguous", "multiple"),
            ("pause",), ("do not", "never"), ("resubmit", "reparent"),
        ))
        self.assertTrue(sentence_with_concepts(
            publication, ("unknown",), ("zero matches",), ("do not resubmit", "do not retry"),
        ))
        self.assertTrue(sentence_with_concepts(
            publication, ("clearly transient",), ("three total", "at most three"),
            ("attempts",), ("preserve",),
        ))
        self.assertTrue(mentions_concepts(
            publication, ("carry", "record"), ("attempt count",), ("before",), ("retry", "create"),
        ))
        self.assertIn("/to-tickets", publication)
        self.assertIn("publication report", publication)
        self.assertIn("child task progress summary", publication)
        self.assertTrue(sentence_with_concepts(
            publication, ("before every issue write",), ("fresh authoritative read",),
            ("compare",), ("intended delta",),
        ))
        self.assertTrue(sentence_with_concepts(
            publication, ("after every write",), ("reread", "re-read"), ("verify",), ("expected state",),
        ))
        self.assertIn("gh issue edit --add-sub-issue", linking)

        self.assertTrue(sentence_with_concepts(
            issue_only, ("issue-only",), ("do not",), ("branch",), ("worktree",),
            ("commit",), ("push",),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("local-artifact",), ("dedicated task branch",),
            ("before",), ("first local file write", "first file write"),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("reuse",), ("same group",), ("clean",),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("worktree",), ("branch",), ("differ",),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("force-pushing",), ("reconcile",),
            ("divergent",), ("uncertain",),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("approval",), ("authorizes", "grants"), ("focused",),
            ("commits",), ("ordinary", "normal", "non-force"), ("pushes",),
            ("dedicated task branch",), ("initial", "first"), ("remote ref", "remote branch"),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("clearly transient",), ("three total", "at most three"),
            ("same ref and commit",), ("uncertain",), ("reconcile",),
        ))
        self.assertTrue(sentence_with_concepts(
            local_artifacts, ("preserve", "retain"),
            ("local artifacts", "commits", "remote branches", "issues"),
            ("do not", "never"), ("delete", "roll back", "amend", "rewrite"),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("this prompt", "generated prompt"), ("snapshot", "self-contained"),
            ("must not require", "does not require"), ("re-read", "read"),
            ("template", "canonical child contract"),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("runtime state", "runtime facts"), ("contradict",),
            ("existing blocker or handoff", "blocker or handoff"), ("stop",),
            ("do not", "never"), ("infer", "compose", "invent"),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("does not",), ("pull request", "pull-request"), ("merge",),
        ))

    def test_child_prompt_template_conditional_matrix_is_deterministic(self):
        template = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        copy_ready = template[template.index("# copy-ready prompt (below):"):]
        conditional_blocks = (
            "### issue-only publication",
            "### local-artifact publication",
            "### optional document integration follow-up",
        )

        def drop_section(text, heading):
            start = text.index(heading)
            endings = [
                position for position in (
                    text.find("\n### ", start + len(heading)),
                    text.find("\n## ", start + len(heading)),
                ) if position != -1
            ]
            end = min(endings) if endings else len(text)
            return text[:start] + text[end + 1:]

        def render(*included):
            prompt = copy_ready
            for heading in conditional_blocks:
                if heading not in included:
                    prompt = drop_section(prompt, heading)
            return re.sub(r"\[[^\]]+\]", "confirmed group fact", prompt)

        issue_only = render("### issue-only publication")
        local_artifacts = render(
            "### local-artifact publication", "### optional document integration follow-up",
        )
        unknown_applicability = render(*conditional_blocks)

        for prompt in (issue_only, local_artifacts, unknown_applicability):
            with self.subTest(prompt=prompt[:40]):
                self.assertIsNone(re.search(r"\[[^\]]+\]", prompt))
                self.assertIsNone(re.search(r"<[^>\n]+>", prompt))
                self.assertIn("self-contained snapshot", prompt)
                self.assertIn("existing blocker or handoff mechanism", prompt)
                self.assertIn("does not open pull requests or merge branches", prompt)

        self.assertIn("do not create or switch branches", issue_only)
        self.assertNotIn("dedicated task branch", issue_only)
        self.assertNotIn("optional document integration follow-up", issue_only)
        self.assertIn("dedicated task branch", local_artifacts)
        self.assertIn("optional document integration follow-up", local_artifacts)
        self.assertNotIn("issue-only publication", local_artifacts)
        self.assertIn("issue-only publication", unknown_applicability)
        self.assertIn("local-artifact publication", unknown_applicability)
        self.assertIn("optional document integration follow-up", unknown_applicability)

    def test_local_artifact_document_integration_handoff_is_scoped(self):
        parent = skill("requirements-to-spec-tickets").lower().replace(chr(96), "")
        prompt = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        manual = (
            ROOT / "tests" / "manual" / "requirements-to-spec-tickets.md"
        ).read_text(encoding="utf-8").lower()
        prompt_handoff = section(prompt, "### optional document integration follow-up")
        scenario = section(manual, "## optional post-workflow document integration")
        overwrite_guard = (("do not overwrite", "never overwrite"), ("destination work",))
        push_guard = (
            ("still requires",),
            ("separate explicit confirmation",),
            ("grilling confirmation", "existing grilling step"),
        )

        self.assertIn("sole normative source", parent)
        self.assertIn("references/child-session-initial-prompt.md", parent)
        self.assertNotIn("### optional document integration follow-up", parent)

        handoff = prompt_handoff
        self.assertTrue(sentence_with_concepts(
            handoff, ("summary",), ("task branch",), ("exact document paths",),
            ("proposed destination branch",), ("before",), ("ask", "asking"),
        ))
        self.assertTrue(sentence_with_concepts(
            handoff, ("approved generated document set",), ("only",),
        ))
        self.assertTrue(sentence_with_concepts(
            handoff, ("affirmative",), ("authorizes",), ("only",),
            ("listed documents",), ("named destination branch",),
            ("focused local commit",), ("does not extend", "doesn't extend"),
            ("task-branch grant",),
        ))
        self.assertTrue(sentence_with_concepts(
            handoff, ("declining", "decline"), ("no clear authorization",),
            ("destination unchanged",), ("task branch",),
        ))
        self.assertTrue(sentence_with_concepts(
            handoff, ("same host agent",), ("same conversation",),
            ("do not", "never"), ("new conversation",), ("subagent",),
        ))
        self.assertTrue(sentence_with_concepts(
            handoff, ("destination is unclear",), ("unrelated changes",),
            ("conflicts",), ("stop",), ("overwrite",),
        ))
        self.assertTrue(sentence_with_concepts(handoff, *overwrite_guard))
        self.assertTrue(sentence_with_concepts(
            handoff, ("destination push", "pushing the destination branch"), ("separate",),
            ("explicit",), ("grilling confirmation", "confirmation from the existing grilling step"),
        ))
        self.assertTrue(sentence_with_concepts(handoff, *push_guard))

        self.assertFalse(sentence_with_concepts("do overwrite destination work", *overwrite_guard))
        self.assertFalse(sentence_with_concepts(
            "the integration authorization does not authorize pushing the destination branch; pushing it does not require the separate explicit confirmation from the existing grilling step",
            *push_guard,
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("disposable repository",), ("authorized",), ("declined",),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("commit",), ("dev",), ("only the listed documents",),
            ("task branch",), ("sentinel",),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("issue-only",), ("application-code branch policy",), ("unchanged",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("unclear", "no uniquely identified destination"),
            ("unrelated changes",), ("conflicts",), ("stop",),
        ))

    def test_complete_group_approval_starts_documentation_phase(self):
        parent = skill("requirements-to-spec-tickets").lower().replace(chr(96), "")
        template = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        grouping = section(parent, "## 2. turn the request into groups")
        contract = section(parent, "## 4. canonical child contract")
        startup = section(template, "## first response and grilling gate")
        workflow = section(template, "## workflow gates")
        publication = section(template, "### local-artifact publication")
        self.assertTrue(sentence_with_concepts(
            grouping, ("complete", "entire", "whole"), ("grouping", "groups"),
            ("approval", "approved"), ("wait", "pause"),
        ))
        self.assertTrue(sentence_with_concepts(
            grouping, ("approval",), ("group",), ("start", "begin"),
            ("canonical child contract",),
        ))
        self.assertTrue(sentence_with_concepts(
            grouping, ("group", "grouping"), ("no", "without", "not"), ("opt-in", "opt in"),
        ))
        self.assertTrue(sentence_with_concepts(
            contract, ("sole normative source",), ("child-executed",), ("template",),
        ))
        self.assertTrue(sentence_with_concepts(
            startup, ("grill-duo-with-docs",), ("frontier",), ("invoke", "run"), ("wait",),
        ))
        self.assertTrue(sentence_with_concepts(
            startup, ("empty", "no answerable questions"),
            ("shared-understanding", "summary"), ("wait", "pause"), ("confirmation", "confirm"),
        ))
        sequence = sentence_with_concepts(
            workflow, ("grill-duo-with-docs",), ("to-spec",), ("to-tickets",),
            ("first", "before", "prior", "this order"), ("then", "next", "order"),
        )
        self.assertTrue(sequence)
        self.assertLess(sequence.index("grill-duo-with-docs"), sequence.index("to-spec"))
        self.assertLess(sequence.index("to-spec"), sequence.index("to-tickets"))
        self.assertTrue(sentence_with_concepts(
            publication, ("approval", "authorize"), ("group",), ("commit",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("confirmation",), ("shared project-document changes",),
        ))

    def test_phase_sources_and_global_prerequisites_have_distinct_failure_scopes(self):
        parent = skill("requirements-to-spec-tickets").lower().replace(chr(96), "")
        template = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        dependencies = section(parent, "## dependencies")
        phase_rules = section(template, "## workflow gates")

        self.assertTrue(mentions_concepts(dependencies, ("skill",), ("tool",)))
        self.assertTrue(sentence_with_concepts(
            dependencies, ("missing",), ("report",), ("stop", "halt"),
        ))
        no_auto_install = sentence_with_concepts(
            dependencies, ("install",), ("not", "never", "without"), ("automatic", "automatically"),
        )
        self.assertTrue(no_auto_install)
        self.assertRegex(no_auto_install, AUTO_INSTALL_PROHIBITION)
        self.assertTrue(sentence_with_concepts(
            phase_rules, ("source",), ("phase",), ("pause", "hold"),
        ))
        self.assertTrue(independent_work_continuation(phase_rules))
        self.assertFalse(independent_work_continuation(
            "A missing source pauses its phase and also pauses every independent eligible phase."
        ))
        self.assertFalse(independent_work_continuation(
            "A missing source pauses its phase and the independent eligible phase is not allowed to continue."
        ))
        self.assertFalse(independent_work_continuation(
            "A missing source pauses its phase, but the unrelated eligible phase will not proceed."
        ))
        self.assertFalse(independent_work_continuation(
            "A missing source pauses its phase, but the unrelated eligible phase is blocked from continuing."
        ))
        self.assertFalse(independent_work_continuation(
            "A missing source pauses its phase, but the unrelated eligible phase is unable to continue."
        ))
        self.assertTrue(sentence_with_concepts(
            phase_rules, ("source",), ("resume", "resuming"), ("re-read", "reread", "check again"),
        ))
        global_rule = sentence_with_concepts(
            phase_rules, ("global", "prerequisite"), ("stop", "halt"), ("install",),
            ("not", "never", "without"),
        )
        self.assertTrue(global_rule)
        self.assertRegex(global_rule, AUTO_INSTALL_PROHIBITION)

        manual = (ROOT / "tests" / "manual" / "requirements-to-spec-tickets.md").read_text(encoding="utf-8").lower()
        phase_scenario = section(manual, "## phase-scoped source failure")
        global_scenario = section(manual, "## missing global dependencies")
        self.assertTrue(sentence_with_concepts(
            phase_scenario, ("source",), ("phase",), ("pause", "hold"),
        ))
        self.assertTrue(independent_work_continuation(phase_scenario))
        self.assertTrue(sentence_with_concepts(
            phase_scenario, ("source",), ("resume", "resuming"), ("re-read", "reread", "check again"),
        ))
        phase_install_rule = sentence_with_concepts(
            phase_scenario, ("install",), ("automatic", "automatically"), ("not", "never", "without"),
        )
        self.assertTrue(phase_install_rule)
        self.assertRegex(phase_install_rule, AUTO_INSTALL_PROHIBITION)
        self.assertTrue(sentence_with_concepts(
            global_scenario, ("skill",), ("tool",), ("preflight",),
        ))
        global_install_rule = sentence_with_concepts(
            global_scenario, ("report", "identify"), ("stop", "halt"), ("install",),
            ("not", "never", "without"), ("automatic", "automatically"),
        )
        self.assertTrue(global_install_rule)
        self.assertRegex(global_install_rule, AUTO_INSTALL_PROHIBITION)

    def test_parent_retains_lifecycle_and_delegates_child_contract(self):
        parent = skill("requirements-to-spec-tickets").lower().replace(chr(96), "")
        template = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        contract = section(parent, "## 4. canonical child contract")
        readiness = section(parent, "## 5. child readiness, handoff, and resumption")
        glossary = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").lower()

        self.assertIn("references/child-session-initial-prompt.md", contract)
        self.assertIn("sole normative source", contract)
        self.assertIn("canonical child contract", glossary)
        self.assertNotIn("canonical child workflow", parent)
        self.assertTrue(sentence_with_concepts(
            contract, ("parent",), ("preflight",), ("grouping approval",),
            ("child creation",), ("readiness",), ("handoff",), ("retry",), ("resumption",),
        ))
        self.assertTrue(sentence_with_concepts(
            contract, ("do not", "never"), ("restate", "duplicate", "redefine"),
            ("child",), ("workflow", "protocol"),
        ))
        self.assertIn("shared checkout", parent)
        self.assertIn("serialize", parent)
        self.assertTrue(sentence_with_concepts(
            readiness, ("parent",), ("first response",), ("canonical child contract",),
            ("evidence",), ("handoff",),
        ))

        for duplicate in (
            "## 5. task branches and git publication",
            "## 6. shared workspace and document writes",
            "### optional document integration follow-up",
            "for every approved group, run `/grill-duo-with-docs` first",
            "before `/to-spec` or `/to-tickets` drafts",
            "add each ticket with",
            "gh issue edit",
            "for an issue-only group, do not create",
            "pass that rule to `/grill-duo-with-docs`",
            "report resulting language mixtures",
            "apply conventional messages",
            "keep spec-specific documents",
        ):
            with self.subTest(duplicate=duplicate):
                self.assertNotIn(duplicate, parent)

        workflow = section(template, "## workflow gates")
        boundaries = section(template, "## boundaries and completion")
        self.assertTrue(sentence_with_concepts(
            workflow, ("grill-duo-with-docs",), ("to-spec",), ("to-tickets",),
        ))
        self.assertTrue(mentions_concepts(
            workflow, ("conventional-git-messages", "conventional messages"),
            ("issue-title",), ("compatible",),
            ("required formats",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("to-spec",), ("headings",), ("to-tickets",), ("structure",),
            ("short, descriptive titles",), ("compatible",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("uniquely named",), ("feature slug",), ("repository conventions",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("only user-confirmed content",), ("project documents",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("shared glossary",), ("decision documents",),
            ("latest-content",), ("semantic-conflict",),
        ))
        self.assertTrue(sentence_with_concepts(
            workflow, ("conclusions conflict",), ("show both",), ("wait",), ("user",),
        ))
        self.assertTrue(sentence_with_concepts(
            boundaries, ("protocol is complete",), ("grill-duo-with-docs",),
            ("to-spec",), ("to-tickets",), ("in order",), ("blocker",), ("stopped",),
        ))
        self.assertIn("gh issue edit --add-sub-issue", workflow)
        self.assertIn("### local-artifact publication", template)
        self.assertIn("### optional document integration follow-up", template)

    def test_manual_conditional_child_prompt_acceptance_covers_no_write_matrix(self):
        manual = (
            ROOT / "tests" / "manual" / "requirements-to-spec-tickets.md"
        ).read_text(encoding="utf-8").lower()
        scenario = section(manual, "## conditional child-prompt acceptance")

        self.assertTrue(mentions_concepts(
            scenario, ("disposable",), ("issue-only",), ("local-artifact",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("fill",), ("no unresolved placeholder", "without unresolved placeholders"),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("statically inapplicable", "static"), ("omit",),
            ("runtime",), ("preserve",),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("unknown applicability",), ("all conditional", "all blocks"),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("contradict",), ("existing blocker or handoff",), ("stop",),
        ))
        self.assertTrue(mentions_concepts(scenario, ("no production", "without production")))

    def test_task_publication_authorization_is_scoped_and_preserves_other_gates(self):
        parent = skill("requirements-to-spec-tickets").lower().replace(chr(96), "")
        template = skill_reference(
            "requirements-to-spec-tickets", "child-session-initial-prompt.md",
        ).lower().replace(chr(96), "")
        protocol = section(template, "## workflow gates")
        git = section(template, "### local-artifact publication")
        target_policy = section(parent, "## 3. create interactive child sessions")

        self.assertTrue(sentence_with_concepts(
            protocol, ("missing", "unavailable"), ("dependency", "prerequisite"),
            ("install",), ("stop", "halt"),
        ))
        self.assertTrue(sentence_with_concepts(
            target_policy, ("normative", "policy"), ("root",), ("agents.md",),
            ("repository",), ("receiving", "target"),
        ))
        self.assertTrue(sentence_with_concepts(
            target_policy, ("source", "installation"), ("agents.md",), ("substitut", "replace"),
        ))

        decision = (
            ROOT / "docs" / "adr" / "0003-task-scoped-write-authorization.md"
        ).read_text(encoding="utf-8").lower()
        self.assertTrue(sentence_with_concepts(
            decision, ("status",), ("root",), ("repository",), ("ticket",), ("checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            decision, ("every other",), ("git",), ("github",), ("write",),
            ("existing",), ("approval gate",),
        ))
        self.assertTrue(permission_clause(
            "Existing group authorization permits force-pushes to other branches.".lower(),
            ("existing",), ("group",), ("authorization",), ("force-push", "force push"),
            ("other branch",),
        ))
        self.assertFalse(permission_clause(
            "Force-pushes require separate approval, but a user may separately authorize them.".lower(),
            ("existing", "current"), ("group",), ("authorization",), ("force-push", "force push"),
            ("other branch",),
        ))

        allowed = authorization_grant_clause(
            git, ("group",), ("commit",), ("push",), ("branch",),
            ("ordinary", "normal", "non-force", "routine"),
            ("initial", "first"), ("remote ref", "remote branch"),
        )
        self.assertTrue(allowed)
        self.assertTrue(mentions_concepts(
            allowed, ("ordinary", "normal", "non-force", "routine"), ("initial", "first"),
            ("remote ref", "remote branch"),
        ))
        scope = sentence_with_concepts(
            git, ("authorization",), ("limited", "only", "restricted", "confined"),
            ("group",), ("branch",), ("unrelated", "other groups"), ("task",),
        )
        self.assertTrue(scope)
        self.assertTrue(mentions_concepts(
            scope, ("unrelated", "other groups"), ("task",),
        ))
        self.assertRegex(scope, TASK_AUTHORIZATION_LIMIT)

        denied = sentence_with_concepts(
            git, ("force-push", "force push"), ("remote-ref", "remote ref", "remote reference"),
            ("delete", "deletion", "remove"), ("other branch", "different branch"),
            ("issue",), ("status",), ("sub-issue", "sub issue"), ("github",), ("write",),
            ("separate approval",), ("retain", "require", "need", "necessary", "must"),
        )
        self.assertTrue(denied)
        self.assertTrue(sentence_with_concepts(
            protocol, ("does not",), ("pull request", "pull-request"), ("merge",),
        ))
        self.assertRegex(
            denied,
            (
                r"\b(?:retain(?:s)?|require(?:s)?|need(?:s)?|must have|must retain)\b"
                r".*\b(?:separate|additional|own)\s+approval\b"
            ),
        )
        self.assertFalse(permission_clause(
            denied, ("current", "same", "approved", "existing"),
            ("group", "task", "branch"), ("authorization", "approval"),
            ("force-push", "force push", "remote-ref deletion", "remote ref deletion",
             "other branch", "pull request", "issue creation", "status change", "comment",
             "label", "sub-issue", "github write"),
        ))

    def test_authorization_contract_accepts_paraphrases_and_rejects_broadening(self):
        grant = (
            "Full-group approval permits routine commits and normal pushes on the group's "
            "dedicated task branch, including the initial remote ref."
        )
        self.assertTrue(sentence_with_concepts(
            grant, ("approval", "authorization"), ("grant", "authorize", "permit", "allow"),
            ("group",), ("commit",), ("push",), ("task branch", "dedicated branch"),
            ("ordinary", "normal", "routine"), ("initial", "first"), ("remote ref", "remote branch"),
        ))
        self.assertTrue(authorization_grant_clause(
            grant, ("group",), ("commit",), ("push",), ("task branch", "dedicated branch"),
            ("ordinary", "normal", "routine"), ("initial", "first"), ("remote ref", "remote branch"),
        ))

        combined_boundary = (
            "Group approval permits routine commits and ordinary pushes on the dedicated task branch, "
            "but does not permit pushes to another branch."
        )
        self.assertTrue(authorization_grant_clause(
            combined_boundary, ("routine",), ("commit",), ("push",), ("task branch",),
        ))
        self.assertTrue(authorization_grant_clause(
            "Group approval permits routine commits and ordinary pushes on its task branch, "
            "and force-pushes require separate approval.",
            ("routine",), ("commit",), ("push",), ("task branch",),
        ))
        self.assertFalse(authorization_grant_clause(
            "Group approval authorizes review, while commits and pushes on the task branch need separate approval.",
            ("commit",), ("push",), ("task branch",),
        ))
        self.assertFalse(authorization_grant_clause(
            "Group approval authorizes review, and commits and pushes on the task branch require separate approval.",
            ("commit",), ("push",), ("task branch",),
        ))
        self.assertFalse(authorization_grant_clause(
            "Group approval authorizes document work, with commits and pushes on its task branch "
            "requiring separate approval.",
            ("commit",), ("push",), ("task branch",),
        ))
        self.assertFalse(authorization_grant_clause(
            "Group approval authorizes document work, with routine commits and pushes on its task branch, "
            "and these require separate approval.",
            ("commit",), ("push",), ("task branch",),
        ))
        self.assertFalse(authorization_grant_clause(
            "Approval is insufficient to authorize focused group commits and normal pushes on the dedicated task branch, "
            "including the initial remote ref.",
            ("commit",), ("push",), ("task branch",), ("initial",), ("remote ref",),
        ))
        self.assertFalse(authorization_grant_clause(
            "Approval alone is insufficient to authorize focused group commits and normal pushes on the dedicated task branch.",
            ("commit",), ("push",), ("task branch",),
        ))
        self.assertTrue(authorization_grant_clause(
            "After group B receives its own approval, that approval permits B to write files, commit, "
            "and push only on B's dedicated task branch.".lower(),
            ("write",), ("commit",), ("push",),
            ("only",), ("dedicated task branch",),
        ))
        paraphrased_denial = (
            "Before separate approval, group B is never authorized to write files, commit, or push "
            "under A's approval."
        ).lower()
        self.assertTrue(sentence_with_concepts(
            paraphrased_denial, ("group b",), ("before",), ("separate approval",),
            ("write",), ("commit",), ("push",), ("under a's approval",),
        ))
        self.assertRegex(paraphrased_denial, TASK_ACTION_DENIAL)

        removed_branch = "Group approval permits routine commits and normal pushes, including the initial push."
        self.assertFalse(sentence_with_concepts(
            removed_branch, ("approval",), ("commit",), ("push",), ("task branch", "dedicated branch"),
        ))

        limited = (
            "Authorization is confined to this group's task branch and cannot transfer to other groups "
            "or later tasks."
        ).lower()
        self.assertTrue(sentence_with_concepts(
            limited, ("authorization",), ("limited", "restricted", "confined"),
            ("group",), ("branch",), ("other groups", "unrelated"), ("task",),
        ))
        self.assertRegex(limited, TASK_AUTHORIZATION_LIMIT)

        broadened = "Authorization extends to every group, task, and branch.".lower()
        self.assertFalse(sentence_with_concepts(
            broadened, ("limited", "restricted", "confined"), ("other groups", "unrelated"),
            ("task",),
        ))
        self.assertNotRegex(broadened, TASK_AUTHORIZATION_LIMIT)

    def test_manual_multiple_groups_covers_authorization_non_carryover(self):
        manual = (ROOT / "tests" / "manual" / "requirements-to-spec-tickets.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## multiple groups in a shared checkout")
        self.assertTrue(sentence_with_concepts(
            scenario, ("group a",), ("only",), ("a's task branch", "group a's branch"),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("group b",), ("only",), ("b's dedicated task branch", "group b's branch"),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("group b",), ("unapproved", "not approved", "without approval"),
        ))
        b_grant = authorization_grant_clause(
            scenario, ("write",), ("commit",), ("push",),
            ("b's dedicated task branch", "group b's branch"),
        )
        self.assertTrue(b_grant)
        self.assertTrue(mentions_concepts(
            b_grant, ("group b", "b's"), ("separate approval", "own approval"), ("only",),
        ))
        no_carry_rule = sentence_with_concepts(
            scenario, ("group b",), ("before", "until"), ("separate approval",),
            ("cannot", "can't", "must not", "may not", "prohibited", "never authorized",
             "isn't authorized", "is not authorized", "not permitted"),
            ("write", "writing", "files"),
            ("commit",), ("push",), ("under a's approval", "under a's authorization"),
            ("separate approval", "own approval"),
        )
        self.assertTrue(no_carry_rule)
        self.assertRegex(
            no_carry_rule,
            (
                r"\b(?:cannot|can't|must not|may not)\s+(?:write|writing|commit|push)\b"
                r"|\b(?:does not|doesn't|cannot|can't|must not)\s+(?:authorize|permit|allow|cover)\b"
                r"|\b(?:never|isn't|is not|aren't|are not|not)\s+"
                r"(?:authorized|permitted|allowed)\b"
            ),
        )
        self.assertNotRegex(
            no_carry_rule,
            r"\b(?:cannot|can't)\s+be\s+(?:blocked|prevented|stopped|prohibited|barred)\b",
        )
        self.assertFalse(permission_clause(
            scenario, ("group b",), ("under a's approval", "under a's authorization"),
            ("write", "writing", "commit", "push"),
        ))
        self.assertFalse(permission_clause(
            "Group B may write under its own approval, not under A's approval.".lower(),
            ("group b",), ("under a's approval",), ("write",),
        ))
        self.assertFalse(permission_clause(
            "Group B may not write under A's approval.".lower(),
            ("group b",), ("under a's approval",), ("write",),
        ))
        for denial in (
            "Group B is never authorized to write under A's approval.",
            "Group B isn't authorized to write under A's approval.",
        ):
            self.assertFalse(permission_clause(
                denial.lower(), ("group b",), ("under a's approval",), ("write",),
            ))
        self.assertTrue(permission_clause(
            "Group B may write under A's approval.".lower(),
            ("group b",), ("under a's approval",), ("write",),
        ))


class SpecImplementLoopBehaviorTests(unittest.TestCase):
    def test_target_language_rule_is_passed_to_documentation_skills(self):
        text = skill("spec-implement-loop").replace(chr(96), "")
        self.assertIn("Pass the target rule to /grill-duo-with-docs", text)
        self.assertNotIn("/grill-with-docs", text)

    def test_multi_root_reference_is_selected_only_after_read_only_deduplication(self):
        intake = section(skill("spec-implement-loop").lower(), "## intake and frontier")

        self.assertIn("after read-only intake and deduplication", intake)
        self.assertIn("if more than one distinct root remains", intake)
        self.assertIn(
            "follow the [multi-root coordination reference](references/multi-root-coordination.md)",
            intake,
        )
        self.assertIn("with one root, continue the single-root workflow below", intake)
        self.assertIn("this skill remains authoritative for procedures shared by both paths", intake)
        self.assertIn("prioritizing dependency order and then root order or issue number", intake)

    def test_multi_root_scope_is_mapped_and_validated_before_selection(self):
        reference = skill_reference("spec-implement-loop", "multi-root-coordination.md").lower()
        listing = section(reference, "## 1. list and validate roots")
        selection = section(reference, "## 2. select and freeze the batch")

        self.assertIn(
            "proposed root-to-ticket mapping with root entries in issue-number order",
            listing,
        )
        self.assertIn(
            "within each root, list explicitly referenced child tickets in issue-number order",
            listing,
        )
        self.assertIn("show blocker edges separately", listing)
        steps = [
            listing.index("detect child tickets listed under multiple roots"),
            listing.index("do not link an overlapping ticket until ownership or decomposition is resolved"),
            listing.index("mark each ticket described as a child task"),
            listing.index("ask once whether to link all missing cases in the validated roots"),
            listing.index("create only approved links"),
            listing.index("verify the resulting native links"),
            listing.index("return to the complete root-to-ticket listing"),
        ]
        self.assertEqual(steps, sorted(steps))
        self.assertIn("choose one owning root or decompose the ticket", listing)
        self.assertIn("pause only affected roots", listing)
        self.assertIn("unaffected roots may continue under their existing authorizations", listing)
        self.assertIn("if a link points to another root", listing)
        self.assertIn("ask for explicit approval for that exact relationship change", listing)
        self.assertIn("approval for missing links does not authorize moving or removing an existing link", listing)
        self.assertIn("if supported github tooling cannot apply and verify the exact change", listing)
        self.assertIn("do not substitute another operation", listing)
        self.assertIn("resume only after a read-only authoritative check confirms the chosen parent", listing)
        self.assertIn("if it cannot be verified, keep the affected roots paused", listing)
        self.assertIn("complete, validated listing", selection)
        self.assertIn("single-root flow", selection)

    def test_multi_root_batch_scope_stays_frozen_through_root_completion(self):
        reference = skill_reference("spec-implement-loop", "multi-root-coordination.md").lower().replace(chr(96), "")
        listing = section(reference, "## 1. list and validate roots")
        selection = section(reference, "## 2. select and freeze the batch")
        tracking = section(reference, "## 5. track acceptance, closure, and rework")
        completion = section(reference, "## 6. complete the batch")

        self.assertIn("if the documents or skill instructions conflict, explain the conflict to the user and pause only affected roots", reference)
        self.assertIn("the caller must not edit skill documents during the run", reference)
        self.assertIn("freeze the selected set for task-start authorization", selection)
        self.assertIn("a newly discovered root stays out of the batch until the user approves the scope change and renewed task-start authorization", selection)
        self.assertIn("pause the affected root with the evidence and resume condition", listing)
        self.assertIn("continue safe independent roots", listing)
        self.assertIn("in-scope acceptance rework returns to the current batch and the same parallel limit", tracking)
        self.assertIn("pause out-of-scope rework and scope expansion; present the proposed scope change to the user and resume only after renewed scope and task-start authorization are approved", tracking)
        self.assertIn("if a newly found root blocks only some selected roots, pause those roots and continue unaffected roots", tracking)
        self.assertIn("the batch stays open until every selected root has reached its completion checkpoint and root close", completion)

    def test_multi_root_task_start_authorization_scopes_cross_root_operations(self):
        reference = skill_reference("spec-implement-loop", "multi-root-coordination.md").lower()
        preparation = section(reference, "## 3. prepare and authorize the batch")
        adr_text = " ".join((
            ROOT / "docs" / "adr" / "0003-task-scoped-write-authorization.md"
        ).read_text(encoding="utf-8").lower().split())

        self.assertTrue(sentence_with_concepts(
            preparation, ("cross-root dependency",),
            ("source-root-to-dependent-root", "source root to dependent root"),
        ))
        operation = sentence_with_concepts(
            preparation, ("source root", "source-root"),
            ("dependent root", "dependent-root"), ("destination",),
            ("creates", "merges"),
        )
        self.assertTrue(operation)
        self.assertTrue(mentions_concepts(
            operation, ("branch",), ("worktree", "branch"),
            ("ticket branch", "integration branch"),
        ))
        self.assertTrue(sentence_with_concepts(
            preparation, ("ambiguous",), ("ask", "clarify"),
            ("pause",), ("dependent root",),
        ))

        worktree_prep = sentence_with_concepts(
            preparation, ("worktrees",), ("cross-root operations",),
        )
        authorization = sentence_with_concepts(
            preparation, ("single", "one"), ("task-start authorization",),
            ("frozen batch",),
        )
        authorized_operations = sentence_with_concepts(
            preparation, ("after approval",), ("only",), ("listed",),
            ("cross-root operations",),
        )
        dispatch = sentence_with_concepts(
            preparation, ("dispatch",), ("limit",), ("operations",),
            ("succeeded", "success"),
        )
        self.assertTrue(worktree_prep)
        self.assertTrue(authorization)
        self.assertTrue(authorized_operations)
        self.assertTrue(dispatch)
        self.assertLess(preparation.index(worktree_prep), preparation.index(authorization))
        self.assertLess(preparation.index(authorization), preparation.index(authorized_operations))
        self.assertLess(preparation.index(authorization), preparation.index(dispatch))
        self.assertTrue(sentence_with_concepts(
            preparation, ("per-root",), ("do not", "not request"),
            ("authorization", "grant"),
        ))

        batch_grant = sentence_with_concepts(
            adr_text, ("grant",), ("only",), ("listed resources", "listed"),
            ("categories", "actions"), ("batch",),
        )
        cross_root_scope = sentence_with_concepts(
            adr_text, ("cross-root",), ("source root",), ("dependent root",),
            ("destination",), ("operation", "branch"),
        )
        self.assertTrue(batch_grant)
        self.assertTrue(cross_root_scope)
        self.assertTrue(sentence_with_concepts(
            adr_text, ("authorization",), ("only",),
            ("listed cross-root operations",), ("batch",),
        ))
        self.assertTrue(sentence_with_concepts(
            adr_text, ("per-root",), ("replaces", "one"),
            ("authorization",), ("batch",),
        ))

    def test_task_start_authorization_covers_frozen_scope_before_dispatch(self):
        plan = section(skill("spec-implement-loop").lower(), "## plan the graph and reusable worktree pool")
        task_start = next(line for line in plan.splitlines() if line.strip().startswith("7."))

        self.assertTrue(mentions_concepts(
            task_start, ("freeze", "frozen"), ("batch",), ("authorization",),
            ("before",), ("dispatch",),
        ))
        self.assertTrue(mentions_concepts(
            task_start, ("root",), ("repository",), ("integration branch",),
            ("worktree",), ("ticket assignment",), ("action categories",),
            ("issue targets",), ("cross-root operation",),
        ))
        gate = sentence_with_concepts(
            task_start, ("grant",), ("required scope",), ("dispatch",),
        )
        self.assertTrue(gate)
        self.assertRegex(gate, r"\b(?:until|only after|after)\b")
        self.assertTrue(sentence_with_concepts(
            task_start, ("pending",), ("declined",), ("incomplete",),
            ("dispatch",), ("implementation conversation",),
        ))
        self.assertTrue(sentence_with_concepts(
            task_start, ("worker",), ("only",), ("grant", "authorization"),
            ("ticket",), ("resources",), ("actions", "categories"),
        ))
        self.assertTrue(sentence_with_concepts(
            task_start, ("worker",), ("another ticket", "sibling ticket"),
            ("authorization", "grant"), ("must not", "cannot"),
        ))
        self.assertTrue(sentence_with_concepts(
            task_start, ("unlisted",), ("gated", "blocked"),
            ("actions", "resources"),
        ))

    def test_multi_root_scheduler_shares_limit_and_releases_safe_slots(self):
        reference = skill_reference("spec-implement-loop", "multi-root-coordination.md").lower().replace(chr(96), "")
        preparation = section(reference, "## 3. prepare and authorize the batch")
        scheduling = section(reference, "## 4. schedule queues and gate prerequisites")
        acceptance = section(reference, "## 5. track acceptance, closure, and rework")

        self.assertIn("before the first implementation conversation, ask once for a single batch-wide parallel limit", preparation)
        self.assertIn("apply that cap across roots to every dispatch and refill throughout the batch", preparation)
        self.assertIn("unlimited still cannot exceed the clean, available worker slots", preparation)
        self.assertTrue(sentence_with_concepts(
            scheduling, ("worker",), ("only",), ("grant", "authorization"),
            ("ticket",),
        ))
        self.assertTrue(sentence_with_concepts(
            scheduling, ("worker",), ("another ticket", "sibling ticket"),
            ("authorization", "grant"), ("must not", "cannot"),
        ))
        self.assertLess(
            preparation.index("before the first implementation conversation"),
            preparation.index("dispatch planned work only after this limit is set"),
        )
        self.assertIn("count active implementation conversations across all selected roots against the same limit", scheduling)
        self.assertIn("refill capacity as work completes without exceeding the shared limit or available slots", scheduling)
        self.assertIn("check for newly eligible work on the agreed 15-minute cadence", scheduling)
        self.assertIn("stop checking once every selected root has an implementation conversation", scheduling)
        self.assertIn("do not interrupt an active worker when newly eligible work changes queue order", scheduling)
        self.assertIn("reuse an idle slot only when it is safe and its workspace is clean", scheduling)
        self.assertIn("release its worker slot at root_checkpoint", acceptance)
        self.assertIn("lightweight wait for final user acceptance or closure does not consume an implementation slot", acceptance)

    def test_manual_authorization_acceptance_covers_worker_scope_and_dispatch_gates(self):
        manual = (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## graph planning and reusable worktree pool")

        self.assertTrue(sentence_with_concepts(
            scenario, ("ticket a",), ("ticket b",), ("worker",), ("only",),
            ("grant", "authorization"), ("resources",), ("actions",),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("another ticket", "sibling ticket"), ("resources",),
            ("actions",), ("blocked",),
        ))
        self.assertTrue(sentence_with_concepts(
            scenario, ("pending",), ("declined",), ("incomplete",),
            ("no worker", "no implementation conversation"), ("starts", "dispatch"),
        ))

    def test_cross_root_prerequisites_are_resolved_and_integrated_before_dispatch(self):
        reference = skill_reference("spec-implement-loop", "multi-root-coordination.md").lower().replace(chr(96), "")
        preparation = section(reference, "## 3. prepare and authorize the batch")
        scheduling = section(reference, "## 4. schedule queues and gate prerequisites")

        self.assertIn("if the required base or source branch is ambiguous, ask which existing branch to use or which source branch to merge", preparation)
        self.assertIn("pause only the affected dependent root until resolved", preparation)
        self.assertIn("do not infer a branch or merge operation", preparation)
        self.assertIn("the plan and task-start authorization must explicitly name the source root branch and its merge into the dependent integration branch", preparation)
        self.assertIn("creating a dependent ticket branch from the source does not substitute for or authorize that merge", preparation)
        self.assertIn("merge that branch into the dependent root as authorized; dispatch the dependent ticket only after the merge succeeds", scheduling)
        self.assertIn("do not wait for the source root's full queue or final acceptance", scheduling)
        self.assertIn("a blocked prerequisite or merge conflict pauses only the affected dependent root", scheduling)
        self.assertIn("continue other roots with ready tickets", scheduling)
        self.assertLess(
            preparation.index("if the required base or source branch is ambiguous"),
            preparation.index("request the single task-start authorization defined by the main skill"),
        )

    def test_status_sync_authorization_is_repository_and_checkpoint_scoped(self):
        text = skill("spec-implement-loop").lower().replace(chr(96), "")
        authorization = section(text, "## plan the graph and reusable worktree pool")
        lifecycle = section(text, "## root-run lifecycle")
        issue_loop = section(text, "## issue loop")
        status_retry_rule = next(
            line for line in text.splitlines() if line.startswith("ticket and root status-sync writes")
        )

        for detail in (
            "reconcile an uncertain outcome before retrying",
            "retry only transient failures up to three total attempts",
            "do not retry permanent failures",
            "preserve confirmed independent status updates if a later status sync fails",
        ):
            self.assertIn(detail, status_retry_rule)

        self.assertFalse("issue #143" in text, "Issue #143 cannot provide reusable status authorization.")
        self.assertTrue(sentence_with_concepts(
            authorization, ("root",), ("repository", "repo"), ("ticket",), ("status",),
            ("limited", "only", "scoped"),
        ))
        self.assertTrue(sentence_with_concepts(
            authorization, ("status",), ("only", "limited"), ("ticket",), ("root",), ("checkpoint",),
        ))
        denied = sentence_with_concepts(
            authorization, ("status-sync authorization", "status synchronization"),
            ("not", "cannot", "prohibited", "outside"),
            ("issue",), ("comment",), ("label",), ("sub-issue", "sub issue"),
            ("pull request", "pull-request"), ("merge",), ("github",), ("write",),
            ("authorize", "permit"),
        )
        self.assertTrue(denied, "The status-sync scope must distinguish status changes from other writes.")
        self.assertRegex(
            denied,
            r"\b(?:does not|doesn't|cannot|can't|must not|never)\s+(?:authorize|permit|allow|cover)\b",
        )
        self.assertFalse(status_sync_grant_clause(
            authorization, NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status-sync authorization is status-only, but a separate user approval authorizes a comment.".lower(),
            ("comment",),
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status-sync authorization permits status changes, and the user separately authorizes issue creation.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status-sync authorization permits status changes, and a separate approval from the user "
            "authorizes a comment.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status-sync authorization permits status changes, and a separate approval by the user "
            "authorizes a comment.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status-sync authorization permits status changes, and issue creation is separately "
            "authorized by the user.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status sync permits status changes and allows comments only with separate user approval.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status sync allows issue creation only after separate user approval.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status sync may allow issue creation, but only after a separate approval.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status sync may allow issue creation, but only if separate approval is granted.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status sync may allow issue creation, but only when a separate approval is in place.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertFalse(status_sync_grant_clause(
            "Status-sync authorization permits status changes on the supplied root issue.".lower(),
            NON_STATUS_WRITES,
        ))
        self.assertTrue(status_sync_grant_clause(
            "Status sync can create an issue.".lower(), NON_STATUS_WRITES,
        ))
        self.assertTrue(status_sync_grant_clause(
            "Status sync may label an issue.".lower(), NON_STATUS_WRITES,
        ))
        self.assertTrue(status_sync_grant_clause(
            "Status-sync authorization only permits status changes. Status-sync authorization also permits issue creation.".lower(),
            ("issue creation",),
        ))

        ticket_checkpoint = lifecycle.index("| ticket_checkpoint")
        ticket_sync = lifecycle.index("| status_sync")
        root_sync = lifecycle.index("| root_status_sync")
        root_checkpoint = lifecycle.index("| root_checkpoint")
        self.assertLess(ticket_checkpoint, ticket_sync)
        self.assertLess(ticket_sync, root_sync)
        self.assertLess(root_sync, root_checkpoint)
        ticket_checkpoint_rule = next(
            line for line in lifecycle.splitlines() if "| ticket_checkpoint |" in line
        )
        self.assertTrue(mentions_concepts(ticket_checkpoint_rule, ("review",), ("evidence",), ("issue loop",)))
        root_status_rule = next(line for line in lifecycle.splitlines() if "| root_status_sync |" in line)
        self.assertTrue(mentions_concepts(
            root_status_rule, ("synced root status",), ("retry and reconciliation",), ("completion gate",),
        ))
        root_checkpoint_rule = next(line for line in lifecycle.splitlines() if "| root_checkpoint |" in line)
        self.assertTrue(mentions_concepts(
            root_checkpoint_rule, ("explicit approval", "approval"), ("complete", "completion"),
        ))
        remediation = skill_reference(
            "spec-implement-loop",
            "final-review-remediation.md",
        ).lower().replace(chr(96), "")
        completion = section(remediation, "## completion gate")
        self.assertTrue(sentence_with_concepts(
            completion, ("status synchronization", "status_sync"), ("never", "does not"),
            ("approval",), ("root",), ("complete",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion, ("root status synchronization",), ("task-start grant",),
            ("without a separate approval pause",), ("same retry and reconciliation rules",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion, ("current complete review",), ("root issue",), ("completed",),
            ("sync", "synchronization"), ("task-start grant",),
        ))

        ticket_sync_rule = next(line for line in issue_loop.splitlines() if line.lstrip().startswith("6."))
        self.assertTrue(mentions_concepts(
            ticket_sync_rule, ("internal ticket review", "review checkpoint"),
            ("confirmed authorized push", "confirmed push"), ("ticket's status", "ticket status"),
            ("task-start grant", "batch grant"), ("does not wait for human approval",),
        ))
        self.assertIn("apply the shared bounded retry rules to status sync", ticket_sync_rule)
        root_sync_rule = next(line for line in issue_loop.splitlines() if line.lstrip().startswith("7."))
        self.assertTrue(mentions_concepts(
            root_sync_rule, ("final-review remediation reference",), ("handoff",), ("partial results",),
            ("permanent records",), ("retry and reconciliation",), ("completion gate",),
        ))
        approval_gate = completion.index("separate per-root exception is approved")
        record_gate = completion.index("complete append-only record is confirmed", approval_gate)
        part_gate = completion.index("every record part must be confirmed", record_gate)
        sync_gate = completion.index("before root status synchronization", part_gate)
        self.assertLess(approval_gate, record_gate)
        self.assertLess(record_gate, part_gate)
        self.assertLess(part_gate, sync_gate)

        interruption = sentence_with_concepts(
            lifecycle, ("restart", "interruption", "resume"), ("reconcile", "re-read"),
            ("root",), ("ticket",), ("repository",), ("status",), ("write",),
        )
        self.assertTrue(interruption)

    def test_per_root_exception_requires_current_review_and_separate_approval(self):
        text = skill("spec-implement-loop").lower().replace(chr(96), "")
        lifecycle = section(text, "## root-run lifecycle")
        remediation = skill_reference(
            "spec-implement-loop",
            "final-review-remediation.md",
        ).lower().replace(chr(96), "")
        partial = section(remediation, "## partial results and per-root exceptions")
        records = section(remediation, "## permanent append-only records")
        lifecycle_rule = next(
            line for line in lifecycle.splitlines() if "| root_exception |" in line
        )

        self.assertTrue(mentions_concepts(
            lifecycle_rule, ("one-track partial result",), ("per-root exception",), ("append-only record",),
            ("partial results and per-root exceptions",), ("permanent append-only records",),
        ))
        self.assertLess(lifecycle.index("| review"), lifecycle.index("| root_exception"))
        self.assertLess(lifecycle.index("| root_exception"), lifecycle.index("| root_status_sync"))
        self.assertLess(lifecycle.index("| root_status_sync"), lifecycle.index("| root_checkpoint"))

        self.assertIn("partial-mode approval is not a root exception", partial)
        self.assertIn(
            "does not authorize issue comments, status synchronization, or completion",
            partial,
        )
        self.assertIn("after every remediation code change", partial)
        self.assertIn("re-freeze", partial)
        self.assertIn("rerun every routed track", partial)
        self.assertIn("re-freeze the scope, checks, and exclusions", partial)
        self.assertIn("manifest.checks", partial)
        self.assertIn("manifest.exclusions", partial)
        self.assertIn("new partial-mode approval", partial)
        self.assertIn("bound to its latest blocked artifact", partial)
        self.assertIn(
            "only after the latest review is current and final verification is complete",
            partial,
        )
        for field in (
            "starting oid",
            "final oid",
            "manifest digest",
            "scope digest",
            "missing track",
            "residual risk",
            "loss of independence",
            "permanent partial state",
        ):
            self.assertIn(field, records)
        self.assertIn("do not infer approval", records)

    def test_final_review_requires_pinned_requirements(self):
        final_review = section(
            skill("spec-implement-loop").lower().replace(chr(96), ""),
            "## final review",
        )
        completion = section(
            skill_reference(
                "spec-implement-loop",
                "final-review-remediation.md",
            ).lower(),
            "## completion gate",
        )

        self.assertIn("--require-requirements", final_review)
        self.assertIn("manifest.input_status.requirements", final_review)
        self.assertIn("included", final_review)
        self.assertIn("missing, empty, whitespace-only, or `not_assessed`", completion)
        self.assertIn("cannot pass the final-review gate, partial mode, or the per-root exception", completion)
        self.assertIn("deferred and final verification passes", completion)

    def test_final_review_has_one_canonical_source_and_navigable_lifecycle_map(self):
        text = skill("spec-implement-loop").lower().replace(chr(96), "")
        lifecycle = section(text, "## root-run lifecycle")
        final_review = section(text, "## final review")
        reference = skill_reference(
            "spec-implement-loop",
            "final-review-remediation.md",
        ).lower()
        manual = (
            ROOT / "tests" / "manual" / "spec-implement-loop.md"
        ).read_text(encoding="utf-8").lower()
        manual_navigation = section(manual, "## canonical final-review navigation")

        canonical = {
            "## complete-report handoff": "complete-report-handoff",
            "## partial results and per-root exceptions": "partial-results-and-per-root-exceptions",
            "## permanent append-only records": "permanent-append-only-records",
            "## retry and reconciliation": "retry-and-reconciliation",
            "## completion gate": "completion-gate",
        }
        for heading in canonical:
            self.assertIn(heading, reference)

        for state in (
            "intake",
            "ready",
            "implement",
            "verify",
            "review",
            "remediate",
            "commit",
            "push",
            "ticket_checkpoint",
            "status_sync",
            "root_exception",
            "root_status_sync",
            "root_checkpoint",
            "blocked",
            "completed",
        ):
            self.assertIn(f"| {state} |", lifecycle)

        for anchor in canonical.values():
            self.assertIn(
                f"references/final-review-remediation.md#{anchor}",
                " ".join(lifecycle.split()),
            )

        for phrase in (
            "exactly as received",
            "three total attempts",
            "separate issue-comment write approval",
            "no unhandled p0/p1",
            "partial-mode approval",
            "permanent partial state",
        ):
            self.assertNotIn(phrase, lifecycle)
            self.assertNotIn(phrase, final_review)

        self.assertNotIn("### partial root exception", text)
        for anchor in canonical.values():
            self.assertIn(
                f"../../skills/spec-implement-loop/references/final-review-remediation.md#{anchor}",
                manual_navigation,
            )
        self.assertIn(
            "without restating exception conditions, thresholds, or approval ordering",
            manual_navigation,
        )
        self.assertIn(
            "../../skills/parallel-code-review/references/contract.md#evidence-boundary",
            manual,
        )

    def test_per_root_exception_record_is_append_only_and_blocks_status(self):
        remediation = skill_reference(
            "spec-implement-loop",
            "final-review-remediation.md",
        ).lower().replace(chr(96), "")
        partial = section(remediation, "## partial results and per-root exceptions")
        records = section(remediation, "## permanent append-only records")
        retry = section(remediation, "## retry and reconciliation")
        completion = section(remediation, "## completion gate")

        self.assertIn("separate issue-comment write approval", records)
        self.assertIn("/conventional-git-messages", records)
        self.assertIn("target root repository's root agents.md", records)
        self.assertIn("latest partial-mode approval source and evidence", records)
        self.assertIn("blocked result path and sha-256", records)
        self.assertIn("root-exception approval source and evidence", records)
        self.assertIn("append-only", records)
        self.assertIn("exactly as received", records)
        self.assertIn("normalized findings and native metadata", records)
        self.assertIn("exactly one complete report", records)
        self.assertIn("each part carries its part label and only its slice", records)
        self.assertIn("part n/m", records)
        self.assertIn("no duplication, truncation, change, or omission", records)
        self.assertIn("every part is confirmed", records)
        self.assertIn("before root status synchronization", retry)
        self.assertIn("reconcile", retry)
        self.assertIn("three total attempts", retry)
        self.assertIn("root completion checkpoint remains mandatory", completion)
        self.assertIn("no other github writes", partial)
        self.assertLess(
            records.index("invoke /conventional-git-messages"),
            records.index("obtain the separate per-root exception approval"),
        )
        self.assertLess(
            records.index("obtain the separate per-root exception approval"),
            records.index("freeze the final comment series"),
        )
        self.assertLess(
            records.index("freeze the final comment series"),
            records.index("separate issue-comment write approval"),
        )
        glossary = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8").lower()
        self.assertIn("**per-root exception**:", glossary)
        self.assertIn("_avoid_: partial root exception", glossary)
        self.assertIn("one-track partial review", remediation)
        self.assertIn("separate per-root exception", remediation)
        self.assertIn("new partial-mode approval bound to its latest blocked artifact", remediation)
        self.assertIn("exactly as received", remediation)
        self.assertIn("does not make the review complete or passing", remediation)

    def test_manual_per_root_exception_covers_record_and_checkpoint(self):
        manual = (
            ROOT / "tests" / "manual" / "spec-implement-loop.md"
        ).read_text(encoding="utf-8").lower()
        scenario = section(manual, "## per-root exception")

        self.assertIn("partial-mode approval", scenario)
        self.assertIn("does not authorize the root exception", scenario)
        self.assertIn("use the completed report for remediation", scenario)
        self.assertIn("change code", scenario)
        self.assertIn("reruns every routed track", scenario)
        self.assertIn("new partial-mode approval bound to that artifact", scenario)
        self.assertIn("neither the old reports nor the old approval are reused", scenario)
        self.assertIn("exactly as received", scenario)
        self.assertIn("/conventional-git-messages", scenario)
        self.assertIn("before any approval", scenario)
        self.assertIn("blocked-artifact digest", scenario)
        self.assertIn("root-exception approval", scenario)
        self.assertIn("exactly once across ordered", scenario)
        self.assertIn("byte-for-byte unchanged", scenario)
        self.assertIn("part n/m", scenario)
        self.assertIn("re-read", scenario)
        self.assertIn("status synchronization waits", scenario)
        self.assertIn("for a current complete review", scenario)
        self.assertIn("before the separate root completion checkpoint", scenario)
        partial_gate = scenario.index("for a partial review, confirm root status does not synchronize")
        exception_gate = scenario.index("separate per-root exception is approved", partial_gate)
        record_gate = scenario.index("every append-only record part is confirmed", exception_gate)
        sync_gate = scenario.index("after synchronization", record_gate)
        self.assertLess(partial_gate, exception_gate)
        self.assertLess(exception_gate, record_gate)
        self.assertLess(record_gate, sync_gate)
        self.assertIn("root completion checkpoint", scenario)

    def test_manual_status_scenario_covers_repository_and_operation_boundaries(self):
        manual = (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8").lower()
        scenario = section(manual, "## task-scoped commits and pushes")
        status_scenario = sentence_with_concepts(
            scenario, ("repository a", "repo a"), ("repository b", "repo b"),
            ("root",), ("ticket",), ("status",), ("checkpoint",),
            ("unchanged", "unmodified"),
        )
        self.assertTrue(status_scenario)
        self.assertTrue(sentence_with_concepts(
            scenario, ("repository a", "repo a"), ("in-repository ticket",),
            ("cross-repository ticket",), ("repository b", "repo b"),
        ))
        self.assertFalse("issue #143" in status_scenario, "Manual scenario must not rely on Issue #143.")

        denial = sentence_with_concepts(
            scenario, ("status-sync authorization", "status sync authorization"),
            ("not", "cannot", "outside", "prohibited"),
            ("issue",), ("comment",), ("label",), ("sub-issue", "sub issue"),
            ("pr", "pull request"), ("merge",), ("github",), ("write",),
        )
        self.assertTrue(denial)
        self.assertRegex(
            denial,
            r"\b(?:does not|doesn't|cannot|can't|must not|never)\s+(?:authorize|permit|allow|cover)\b",
        )
        self.assertFalse(status_sync_grant_clause(
            scenario, NON_STATUS_WRITES + ("pr action",),
        ))


def normalized_doc(text):
    return text.lower().replace("`", "")


class IncrementalFinalReviewContractTests(unittest.TestCase):
    """Behavior contracts for approved incremental final-review rounds."""

    def setUp(self):
        self.reference = normalized_doc(
            skill_reference("spec-implement-loop", "final-review-remediation.md")
        )
        self.skill_text = normalized_doc(skill("spec-implement-loop"))
        self.remediation = section(self.reference, "## remediation procedure")
        self.incremental = section(self.reference, "## incremental final-review rounds")
        self.envelope = section(
            self.incremental,
            "### incremental-review envelope authorization",
        )
        self.eligibility = section(
            self.incremental,
            "### incremental round eligibility and dispatch",
        )
        self.accounting = section(
            self.incremental,
            "### envelope accounting, exhaustion, and expiry",
        )
        self.withdrawal = section(
            self.incremental,
            "### prospective withdrawal and amendment",
        )
        self.delta = section(
            self.incremental,
            "### exact delta scope, baseline, and freshness",
        )
        self.replacement = section(
            self.incremental,
            "### changed candidate and replacement rounds",
        )
        self.inputs = section(
            self.incremental,
            "### incremental review inputs and report preservation",
        )
        self.attribution = section(
            self.incremental,
            "### causal attribution and advisory observations",
        )
        self.promotion = section(
            self.incremental,
            "### promotion of advisory observations into findings",
        )
        self.reversal = section(
            self.incremental,
            "### reversal and supersession of coordinator promotions",
        )
        self.boundary = section(
            self.incremental,
            "### reversal start boundaries for approved work",
        )
        self.completion = section(
            self.incremental,
            "### post-completion correction and reopening",
        )

    def test_ordinary_three_round_stop_and_envelope_authorization(self):
        self.assertIn("allow at most three rounds", self.remediation)
        self.assertTrue(sentence_with_concepts(
            self.remediation, ("round three",), ("p0/p1",), ("final review spec",),
            ("stop",), ("/to-tickets",), ("fix pass",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.incremental, ("rounds 1-3",), ("full accumulated",),
            ("remain", "unchanged", "without change"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.incremental, ("round-three",), ("p0/p1",), ("stop",),
            ("incremental round",), ("never", "not"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("explicit user approval",), ("named root",),
            ("additional",), ("incremental review rounds",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("default",), ("three",), ("each covered root", "per covered root", "each named root"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("user",), ("fewer", "more", "different"), ("number",),
            ("named root",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("allowance",), ("never transfers", "does not transfer", "no transfer"),
            ("between roots", "another root", "root"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("only after",), ("round-three stop", "round-three",),
            ("separately approved",), ("complete",), ("verification",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("approving remediation",), ("never",),
            ("envelope",), ("implication", "by implication"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("approving an envelope", "envelope"), ("never",),
            ("repair",), ("new p0/p1", "p0/p1 finding"),
        ))
        final_review = section(self.skill_text, "## final review")
        self.assertTrue(sentence_with_concepts(
            final_review, ("--range <starting-oid>...<final-oid>",),
            ("full commit object ids", "exact object ids"), ("once",),
        ))
        self.assertTrue(sentence_with_concepts(
            final_review, ("after the ordinary round-three stop",), ("incremental round",),
            ("only under",),
        ))

    def test_dispatch_eligibility_and_allowance_accounting(self):
        self.assertTrue(sentence_with_concepts(
            self.envelope, ("before each dispatch",),
            ("round number",), ("remaining allowance",), ("exact baseline and candidate object ids",),
            ("commit set",), ("net diff",), ("historical status",), ("frozen inputs",),
            ("verifies",), ("eligible",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.eligibility, ("active",), ("incremental-review envelope", "envelope", "allowance"),
            ("at least one unconsumed slot", "unconsumed slot"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.eligibility, ("remediation batch",), ("separately approved",),
            ("complete",), ("verification",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.eligibility, ("active allowance",), ("complete",), ("verification", "verified"),
            ("without",), ("fresh per-round user approval", "per-round user approval"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.eligibility, ("allowance",), ("exhausted", "exceeding", "exceeds"),
            ("blocks", "block", "stop"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.eligibility, ("unapproved change",), ("blocks", "block"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("dispatched incremental round",), ("consumes",),
            ("exactly one slot", "one slot"), ("regardless",),
        ))
        for outcome in ("clean", "p2", "p0/p1", "incomplete", "abstains"):
            self.assertIn(outcome, self.accounting)
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("blocked before dispatch",), ("consumes no slot", "no slot"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("runtime failure",), ("retried",), ("same frozen request and scope",),
            ("consumes no additional slot", "no additional slot"),
        ))
        self.assertTrue(mentions_concepts(
            self.accounting, ("ordinary rounds are 1, 2, and 3",),
            ("incremental rounds begin at 4",), ("5, 6",),
            ("across renewed envelopes",), ("never resets",),
            ("own rounds separately", "separately"),
        ))
        self.assertIn("corrections", self.accounting)
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("exhausted",), ("stop",), ("another incremental round",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("after exhaustion",), ("fresh explicit approval",),
            ("again",), ("three",), ("default",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("unused slots expire",), ("root closes",),
            ("reopened", "reopening"), ("never",), ("expired slots", "revives"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.accounting, ("after expiry",), ("fresh explicit envelope", "fresh explicit"),
        ))

    def test_withdrawal_and_amendment_are_append_only_and_prospective(self):
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("withdraw or amend",), ("unspent allowance",), ("per root",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("appended authorization event",), ("original", "approval"),
            ("intact", "preserved", "never edited"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("prospectively",), ("recorded",), ("dispatch boundaries", "dispatch"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("undispatched rounds",), ("do not dispatch", "stopped", "stop"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("already dispatched",), ("may finish",),
            ("valid report",), ("never",), ("stale",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("reducing",), ("below",), ("consumed slots",), ("zero",),
            ("restores no", "restores none", "restore no"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("consumed slots",), ("never restored", "never restored by"),
            ("withdrawal", "amendment"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("increasing",), ("fresh explicit user approval", "fresh explicit approval"),
            ("new number",), ("never",), ("default",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("removing",), ("undispatched rounds",),
            ("without transferring", "no transfer", "never transfers"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("adding or re-adding",), ("explicit approval",), ("naming that root",),
            ("allowance",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("budget control only",), ("do not revoke", "never revoke"),
            ("separately approved",), ("completion checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("user",), ("separately withdraw", "decline completion"),
            ("other approvals", "completion"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.withdrawal, ("valid clean report",), ("completion checkpoint",),
            ("withdrawing",), ("remaining review budget",),
        ))

    def test_exact_delta_scope_and_changed_candidate_invalidation(self):
        self.assertTrue(sentence_with_concepts(
            self.delta, ("exclusive baseline",), ("previous completed review round",),
            ("frozen final object id",), ("inclusive head",), ("new candidate final object id",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("full commit object ids",), ("git merge-base",),
            ("<baseline-oid>",), ("<candidate-oid>",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("non-ancestor",), ("blocks before dispatch",),
            ("never",), ("substitute a merge-base",), ("widen the range",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("freezes",), ("exact baseline and candidate object ids",),
            ("exact commit set",), ("net diff",), ("frozen inputs",),
        ))
        self.assertTrue(mentions_concepts(
            self.delta, ("/parallel-code-review",), ("git-range freeze",),
            ("<baseline-oid>...<candidate-oid>",), ("patch",), ("tree",), ("provenance",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("included changes",), ("only approved remediation",),
            ("code",), ("tests",), ("documentation",), ("configuration",), ("generated changes",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("touches previously reviewed lines",), ("still part of the new delta",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("block the round before dispatch",), ("empty",),
            ("no commits",), ("no net diff",), ("empty patch",),
            ("not an ancestor",), ("unapproved or unrelated",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("merge commit",), ("only when",), ("approved remediation",),
            ("content smuggling",), ("blocks",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("do not",), ("widen the range",), ("exclude",), ("approved changes",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("excluded by an exclusion",), ("fails the freeze",),
            ("disappearing from review",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.delta, ("after freeze",), ("stale",), ("retry and reconciliation",),
        ))

        self.assertTrue(sentence_with_concepts(
            self.replacement, ("bound to",), ("recorded baseline",),
            ("candidate object id",), ("commit set",), ("net diff",), ("inputs",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("any later change",), ("candidate object id",), ("delta",),
            ("inapplicable",), ("blocks closure",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("content-preserving rebase",), ("different candidate object id",),
            ("cannot reuse",), ("approval or report",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("never report",), ("old report",), ("changed code",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("prior dispatch",), ("remains consumed",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("next eligible incremental round",), ("full delta",),
            ("recorded reviewed baseline",), ("new candidate object id",), ("remaining slot",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("replacement review",), ("consumes",), ("remaining slot",),
            ("not a free retry",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("no slot remains",), ("stop",), ("fresh explicit authorization",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.replacement, ("inapplicable report",), ("preserved",), ("historical evidence",),
            ("never rewritten",),
        ))

    def test_incremental_review_reuses_routed_tracks_freeze_and_preserves_reports(self):
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("existing routed review process",), ("unchanged",),
            ("complete routed tracks",), ("route order",), ("review axes",),
            ("report envelope",), ("freeze and provenance",), ("freshness",),
            ("report-completeness",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("do not add",), ("remove",), ("reorder",), ("substitute",),
            ("track",), ("different review skill",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("existing",), ("/parallel-code-review",), ("contract",),
            ("adds no new track", "no new track"), ("standalone",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("every routed track",), ("same frozen delta bundle",),
            ("attestation",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("requirements governing the approved remediation",),
            ("prior reports",), ("historical findings being assessed",),
            ("pinned requirement inputs",), ("old reports are evidence",),
            ("not replacement reviews",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("historical finding",), ("claims to resolve", "claim"),
            ("assess",), ("resolve",), ("approved delta",), ("not evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("--require-requirements",), ("missing",), ("empty",),
            ("whitespace-only",), ("not_assessed",), ("cannot pass",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("standards",), ("checks",), ("exclusions",), ("freshness",),
            ("delta bundle",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("stale",), ("failed",), ("blocked",), ("incomplete",),
            ("unverified",), ("not a complete current report",), ("cannot pass",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("preserve",), ("original complete track report",),
            ("advisory observation",), ("immutable evidence",), ("track identity",),
            ("route order",), ("native content",), ("finding order",),
            ("native reported severity",), ("rationale",), ("observation text",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("do not",), ("merge",), ("remove",), ("rerank",),
            ("reclassify",), ("regrade",), ("truncate",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.inputs, ("earlier reports",), ("history",), ("later round",), ("never rewrites",),
        ))

    def test_incremental_findings_are_causal_and_preexisting_advisories_stay_separate(self):
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("in scope",), ("approved delta",), ("introduces the defect",),
            ("materially increases its exposure",), ("unchanged caller",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("regression",), ("materially exposed",), ("unchanged caller",),
            ("current finding",), ("reported severity",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("surrounding context",), ("unchanged old code",),
            ("not re-reviewed",), ("current scope",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("purely pre-existing defect",), ("untouched code",),
            ("out-of-scope advisory observation",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("preserve",), ("verbatim text",), ("source track",),
            ("report context",), ("native reported severity",), ("rationale",), ("evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("display",), ("prominently",), ("separately",),
            ("never",), ("relabel",), ("regrade",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("not a current finding",), ("historical finding",),
            ("p2 deferred finding",), ("closure blocker",), ("not counted",),
            ("separately authorized scope or mode",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("current findings",), ("ordinary rules",), ("reported severity",),
            ("p0/p1",), ("blocks closure",), ("separate remediation approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("p2 finding",), ("ordinary deferred finding",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.attribution, ("incomplete",), ("blocked",), ("stale",),
           ("supplies no current findings",),
        ))

    def test_incremental_rules_have_canonical_owner_and_navigable_links(self):
        skill_text = self.skill_text
        lifecycle = section(skill_text, "## root-run lifecycle")
        final_review = section(skill_text, "## final review")
        completion = section(skill_text, "## completion and report")
        multi_root = normalized_doc(
            skill_reference("spec-implement-loop", "multi-root-coordination.md")
        )
        tracking = section(multi_root, "## 5. track acceptance, closure, and rework")
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        manual_navigation = section(manual, "## canonical final-review navigation")

        self.assertIn("| incremental_envelope |", lifecycle)
        self.assertIn("| incremental_review |", lifecycle)
        lifecycle_links = " ".join(lifecycle.split())
        for anchor in (
            "incremental-review-envelope-authorization",
            "incremental-round-eligibility-and-dispatch",
            "envelope-accounting-exhaustion-and-expiry",
            "prospective-withdrawal-and-amendment",
            "exact-delta-scope-baseline-and-freshness",
            "changed-candidate-and-replacement-rounds",
            "incremental-review-inputs-and-report-preservation",
            "causal-attribution-and-advisory-observations",
        ):
            self.assertIn(
                f"references/final-review-remediation.md#{anchor}",
                lifecycle_links,
            )
        self.assertLess(lifecycle.index("| review |"), lifecycle.index("| incremental_review |"))
        self.assertLess(lifecycle.index("| incremental_review |"), lifecycle.index("| root_status_sync |"))

        self.assertIn(
            "references/final-review-remediation.md#incremental-final-review-rounds",
            final_review,
        )
        self.assertTrue(mentions_concepts(
            final_review, ("incremental round",), ("--range <baseline-oid>...<candidate-oid>",),
            ("manifest.scope.base",), ("manifest.scope.merge_base",), ("manifest.scope.head",),
            ("--require-requirements",), ("manifest.input_status.requirements",),
        ))
        self.assertNotIn("default maximum of three", skill_text)
        self.assertNotIn("consumes exactly one slot", skill_text)
        self.assertNotIn("exceeding the allowance", skill_text)

        self.assertTrue(sentence_with_concepts(
            completion, ("incremental-review envelope",), ("final report",),
            ("per-root accounting",), ("slots consumed",), ("remaining allowance",),
            ("withdrawal or amendment",),
        ))
        self.assertTrue(sentence_with_concepts(
            tracking, ("incremental",), ("each named root",), ("independently",),
            ("never transfer",),
        ))
        self.assertIn("final-review-remediation.md#incremental-final-review-rounds", tracking)

        for anchor in (
            "incremental-final-review-rounds",
            "incremental-review-envelope-authorization",
            "incremental-round-eligibility-and-dispatch",
            "envelope-accounting-exhaustion-and-expiry",
            "prospective-withdrawal-and-amendment",
            "exact-delta-scope-baseline-and-freshness",
            "changed-candidate-and-replacement-rounds",
            "incremental-review-inputs-and-report-preservation",
            "causal-attribution-and-advisory-observations",
        ):
            self.assertIn(
                f"../../skills/spec-implement-loop/references/final-review-remediation.md#{anchor}",
                manual_navigation,
            )

    def test_manual_incremental_scenarios_cover_authorized_denied_withdrawn_amended_and_retried_paths(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## incremental final-review rounds")

        self.assertIn("disposable repository", scenario)
        self.assertIn("user-visible /spec-implement-loop invocation", scenario)
        self.assertIn("withhold issue or comment writes", scenario)
        self.assertTrue(mentions_concepts(
            scenario,
            ("rounds 1, 2, and 3",), ("full accumulated change",), ("round 3",),
            ("p0/p1",), ("final review spec",),
            ("stops before another remediation or /to-tickets pass",),
            ("no round 4 is dispatched",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("separately approves",), ("incremental-review envelope",),
            ("default maximum of three",), ("different explicit allowance",),
            ("roots a and b",), ("neither root can use the other root's allowance",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("round 4",), ("round 5",), ("round 6",), ("round 7",),
            ("without another per-round approval request",), ("exhausted",),
            ("proposed as a maximum of three",), ("numbering continues at 7",),
            ("consumes exactly one slot",), ("transient runtime failure",),
            ("same frozen request",), ("no additional slot",),
            ("historical status",), ("return only p2 findings", "returns only p2 findings"),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("empty delta",), ("not an ancestor",), ("unapproved or unrelated",),
            ("content outside the approved remediation commit set",),
            ("blocks before dispatch",), ("consumes no slot",),
            ("substituting a merge-base",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("content-preserving rebase",), ("inapplicable",),
            ("never reported as covering the new candidate",),
            ("remaining slot",), ("fresh explicit authorization",),
            ("preserved as history",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("withdrawal",), ("already-dispatched round may finish",),
            ("undispatched rounds stop",), ("appended authorization event",),
            ("original approval is still intact",), ("existing completion checkpoint",),
            ("reduce an allowance",), ("leaves zero remaining",),
            ("fresh explicit number",), ("without transferring",),
            ("re-add",), ("decline completion",), ("expires its unused slots",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("unchanged caller",), ("current finding",), ("purely pre-existing defect",),
            ("untouched code",), ("advisory observation",),
            ("prominently and separately",), ("closure blocker",),
            ("not counted as a current finding",), ("same complete routed tracks",),
            ("--require-requirements",), ("separately authorized scope or mode",),
            ("claims to resolve a historical finding",), ("not evidence of resolution",),
        ))

    def test_historical_reports_findings_and_repeats_remain_in_an_append_only_ledger(self):
        history = section(self.incremental, "### historical finding ledger and preservation")

        self.assertTrue(sentence_with_concepts(
            history, ("original complete track report",), ("advisory observation",),
            ("track identity",), ("route order",), ("native content",), ("report context",),
            ("finding order",), ("native reported severity",), ("rationale",),
            ("immutable", "unchanged", "verbatim"),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("historical finding ledger",), ("append-only",),
            ("stable identity",), ("stable links",),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("never",), ("competing report authority", "competing authority"),
            ("native reports",), ("sole authority",),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("incremental mode",), ("never",), ("deletes",), ("downgrades",),
            ("reclassifies",), ("forgets",), ("historical finding",),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("later complete report", "later report"), ("repeats", "recurs", "recurrence"),
            ("new sighting",), ("linked", "stable link"), ("prior finding",),
            ("new report",), ("evidence",), ("intact",), ("separately",),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("never",), ("deduplicat", "delete", "overwrit", "merg"),
            ("earlier report", "earlier sighting", "earlier evidence"),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("historical p2",), ("remain", "stay"), ("ordinary deferred tickets",),
            ("never", "not"), ("resolved",), ("reclassif", "downgrad"),
        ))
        self.assertTrue(sentence_with_concepts(
            history, ("advisory observations",), ("outside the finding ledger",),
            ("preserved separately",),
        ))

    def test_historical_p0_p1_resolution_requires_all_three_recorded_conditions(self):
        resolution = section(self.incremental, "### resolution evidence and recurrence")

        self.assertTrue(sentence_with_concepts(
            resolution, ("historical p0/p1",), ("resolved only when",), ("all three conditions",),
            ("stable identity",), ("never",), ("one or two", "generic clean delta"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("approved remediation fix", "approved fix"), ("included in",),
            ("reviewed incremental delta",), ("frozen commit set",), ("net diff",),
            ("actually reviewed",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("complete incremental routed review",), ("exact frozen delta",),
            ("explicitly confirms",), ("reviewed candidate",), ("resolves the finding", "fix resolves"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("claim", "remediation claim", "silence"),
            ("not confirmation", "not evidence"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("cumulative root final verification passes",), ("whole accumulated root state",),
            ("not only the delta", "not merely the delta", "not only the changed delta"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("append",), ("resolution evidence",), ("historical finding ledger",),
            ("stable identity",), ("provenance",), ("confirming report",),
            ("reviewed candidate",), ("verification result",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("never edits", "never rewrites"), ("original report",),
            ("original reported severity", "native reported severity", "finding's original reported severity"),
            ("rationale",),
        ))

    def test_missing_resolution_evidence_leaves_a_historical_p0_p1_unresolved(self):
        resolution = section(self.incremental, "### resolution evidence and recurrence")

        self.assertTrue(sentence_with_concepts(
            resolution, ("until all three",), ("remains unresolved",),
            ("continues to block incremental closure",), ("even when",), ("clean",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("fix reviewed without explicit confirmation",),
            ("confirmation for a fix outside the reviewed delta", "fix outside the reviewed delta"),
            ("confirmation without passing cumulative verification",),
            ("cannot append resolution evidence", "no resolution evidence"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("missing",), ("failed",), ("not run",), ("incomplete",),
            ("stale",), ("unverified",), ("not a pass", "cannot pass"),
        ))

    def test_confirmed_resolution_stays_effective_until_reliable_recurrence_or_invalidation(self):
        resolution = section(self.incremental, "### resolution evidence and recurrence")

        self.assertTrue(sentence_with_concepts(
            resolution, ("confirmed resolution",), ("remains effective", "stays effective"),
            ("later closure",), ("does not require",), ("unchanged",), ("re-reviewed",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("only when", "unless"), ("reliable",), ("traceable",),
            ("tied to that finding",), ("recurrence",), ("invalidation",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("complete incremental",), ("report",),
            ("reports the finding again", "reports the same finding again", "recurrence"),
            ("resolves", "resolution", "fix"), ("invalidation", "does not resolve", "not resolved", "again"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("reproduced cumulative",), ("final-verification failure",),
            ("tied to", "relevant to"), ("finding",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("unsupported assertion",), ("speculation",),
            ("stale",), ("incomplete",), ("unresolved dispute",),
            ("not sufficient", "not enough", "insufficient"), ("evidence",),
        ))

    def test_reopened_or_invalidated_resolution_is_appended_without_erasing_history(self):
        resolution = section(self.incremental, "### resolution evidence and recurrence")

        self.assertTrue(sentence_with_concepts(
            resolution, ("append",), ("linked reopened", "reopened or currently-unresolved"),
            ("without erasing", "without deleting", "never erases"),
            ("earlier resolution", "prior resolution"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("earlier resolution", "prior resolution"),
            ("preserved", "remains historical"),
            ("currently reopened", "currently unresolved", "no longer supports closure"),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("only fresh", "fresh appended resolution"),
            ("all three conditions",), ("currently resolved",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("evidence alone",), ("starts no",), ("remediation",),
            ("verification",), ("review",), ("consumes no",), ("empty-delta",),
        ))
        self.assertTrue(mentions_concepts(
            resolution, ("separate approval",), ("incremental round eligibility and dispatch",),
        ))
        self.assertTrue(sentence_with_concepts(
            resolution, ("later rounds", "unchanged old work"),
            ("never clears", "never clear", "does not clear", "do not clear", "cannot clear"),
            ("reopened", "currently unresolved"),
        ))

    def test_incremental_closure_requires_the_full_conjunction_and_separate_completion_approval(self):
        closure = section(self.incremental, "### incremental closure gate and truthful states")

        self.assertTrue(sentence_with_concepts(
            closure, ("incremental closure",), ("only when",),
            ("existing applicable completion condition",), ("all of the following",),
            ("hold",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("every routed track report",), ("current frozen delta",),
            ("complete and current",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("no unhandled current p0/p1",), ("frozen delta",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("every historical p0/p1",), ("appended resolution evidence",),
            ("all three conditions",), ("none is currently reopened",), ("unresolved",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("full cumulative root final verification",), ("whole accumulated root state",),
            ("not only the delta", "not merely the delta"),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("p2 findings",), ("current and historical",),
            ("ordinary deferred tickets",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("conjunctive", "all hold"), ("clean delta alone",),
            ("never",), ("substitute",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("root status synchronization",), ("task-start grant",),
            ("retry",), ("separate explicit",), ("root completion approval", "root_checkpoint"),
            ("never",), ("substitutes", "substitute", "never itself"),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("do not require", "never require"), ("fresh full review",),
            ("unchanged accumulated code",), ("merely to enter", "merely to close"),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("original complete", "original reports"), ("preserved",),
            ("current delta reports",), ("appended resolution evidence",),
            ("cumulative",), ("verification",),
        ))

    def test_complete_clean_delta_with_unresolved_history_is_reported_truthfully(self):
        closure = section(self.incremental, "### incremental closure gate and truthful states")

        self.assertTrue(sentence_with_concepts(
            closure, ("complete and clean",), ("for that delta", "for the frozen delta"),
            ("historical p0/p1",), ("unresolved", "reopened"),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("do not", "never"), ("label", "mark"),
            ("delta report incomplete",), ("root as complete",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("root and loop",), ("remain incomplete",),
            ("waiting for approval",), ("blocked for the specific cause", "specific cause"),
            ("name each missing condition",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("do not synchronize", "never synchronize"), ("root status",), ("completed",),
            ("do not dispatch", "never dispatch"), ("empty-delta",),
        ))
        self.assertTrue(mentions_concepts(
            closure, ("missing approval or evidence",), ("stop",),
            ("without consuming a slot or assigning a round number",),
        ))

    def test_stale_partial_and_per_root_exception_paths_cannot_waive_unresolved_history(self):
        closure = section(self.incremental, "### incremental closure gate and truthful states")

        self.assertTrue(mentions_concepts(
            closure, ("stale",), ("failed",), ("blocked",), ("missing",), ("incomplete",),
            ("partial",), ("cannot pass",), ("complete pass",),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("partial-mode approval", "per-root exception"),
            ("never waives", "never waive", "cannot waive", "does not waive"),
            ("unresolved or reopened historical p0/p1", "unresolved historical p0/p1"),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("per-root exception",), ("does not make",),
            ("one-track partial review complete or passing", "partial review complete or passing"),
            ("only when",), ("every historical p0/p1",),
            ("currently resolved",), ("appended evidence",), ("none is reopened", "none reopened"),
        ))
        self.assertTrue(sentence_with_concepts(
            closure, ("historical p0/p1",), ("blocks root status synchronization",),
            ("that path as well", "as well"),
        ))

    def test_historical_closure_rules_have_canonical_owner_and_navigable_links(self):
        lifecycle = section(self.skill_text, "## root-run lifecycle")
        final_review = section(self.skill_text, "## final review")
        completion_gate = section(self.reference, "## completion gate")
        intro = self.incremental.split("### incremental-review envelope authorization", 1)[0]
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        manual_navigation = section(manual, "## canonical final-review navigation")
        lifecycle_links = " ".join(lifecycle.split())

        for anchor in (
            "historical-finding-ledger-and-preservation",
            "resolution-evidence-and-recurrence",
            "incremental-closure-gate-and-truthful-states",
        ):
            self.assertIn(
                f"references/final-review-remediation.md#{anchor}",
                lifecycle_links,
            )
            self.assertIn(
                f"../../skills/spec-implement-loop/references/final-review-remediation.md#{anchor}",
                manual_navigation,
            )

        self.assertTrue(sentence_with_concepts(
            intro, ("section owns",), ("historical finding",), ("resolution evidence",),
            ("recurrence",), ("incremental closure",), ("truthful states",),
        ))
        self.assertTrue(sentence_with_concepts(
            final_review, ("sole normative source",), ("historical finding",),
            ("resolution",), ("recurrence",), ("incremental closure",), ("completion gate",),
        ))
        self.assertIn(
            "references/final-review-remediation.md#incremental-final-review-rounds",
            final_review,
        )
        self.assertTrue(sentence_with_concepts(
            completion_gate, ("ordinary full round",), ("current complete review",),
            ("p2",), ("final verification",), ("separate root completion checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion_gate, ("incremental round",), ("historical p0/p1",),
            ("incremental closure gate",), ("appended evidence",), ("none is reopened", "none reopened"),
        ))

    def test_manual_historical_resolution_and_incremental_closure_scenarios_cover_obligations(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## incremental final-review rounds")

        self.assertTrue(mentions_concepts(
            scenario, ("original complete track report",), ("advisory observation",),
            ("immutable",), ("track identity",), ("route order",), ("native content",),
            ("report context",), ("finding order",), ("native reported severity",),
            ("rationale",), ("append-only",), ("stable identity",), ("sole authority",),
            ("linked",), ("new sighting",), ("separate evidence",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("historical p2",), ("ordinary deferred tickets",), ("never",),
            ("resolved",), ("advisory",), ("outside the finding ledger",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("approved fix",), ("reviewed incremental delta",),
            ("explicitly confirms",), ("reviewed candidate",),
            ("cumulative root final verification",), ("whole accumulated root state",),
            ("missing explicit confirmation",), ("generic clean",), ("not evidence",),
            ("failed",), ("not run",), ("cannot append resolution evidence"),
            ("appended resolution evidence",), ("stable identity",), ("provenance",),
            ("confirming report",), ("originals",), ("unchanged",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("unsupported assertion",), ("unresolved dispute",),
            ("not sufficient",), ("complete incremental report",), ("recurrence",),
            ("reproduced cumulative",), ("final-verification failure",),
            ("linked reopened",), ("currently-unresolved",), ("earlier resolution",),
            ("preserved",), ("fresh appended resolution evidence",),
            ("all three conditions",), ("unchanged old work",), ("never clear",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("complete and clean",), ("frozen delta",), ("historical p0/p1",),
            ("root remains incomplete",), ("waiting for approval",), ("blocked",),
            ("specific cause",), ("do not synchronize", "does not synchronize", "without synchronizing"),
            ("empty-delta",), ("evidence alone starts no work",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("delta report incomplete", "report itself incomplete"),
            ("conjunctive", "all closure conditions"), ("current frozen delta",),
            ("no unhandled current p0/p1",), ("none is reopened",),
            ("full cumulative root final verification",), ("ordinary deferred tickets",),
            ("task-start grant",), ("separate",), ("root completion approval", "root checkpoint"),
            ("unchanged accumulated code",), ("fresh full review",),
        ))
        self.assertTrue(mentions_concepts(
            scenario, ("stale",), ("failed",), ("blocked",), ("missing",), ("incomplete",),
            ("partial",), ("cannot pass",), ("never waives", "cannot waive"),
            ("unresolved or reopened historical p0/p1",),
            ("per-root exception",), ("complete or passing",), ("existing constraints",),
        ))


    def test_later_reports_and_coordinator_evidence_can_promote_preserved_advisories(self):
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("only in one of two recorded ways",),
            ("later complete routed report",), ("coordinator appends a promotion",),
            ("native reported severity",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("coordinator promotion is permitted only",),
            ("already has a native reported severity",),
            ("ungraded observation",), ("never receives a coordinator-assigned severity",),
            ("only when a complete reviewer finding",), ("current finding with that severity",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion,
            ("later complete routed report that reports a preserved advisory observation as a current incremental finding",),
            ("native attribution",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("linked classification event",), ("citing that report",),
            ("native reported severity",), ("neither the coordinator",),
            ("assigns a different one",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("generic mention",),
            ("partial, stale, failed, or incomplete report",), ("never converts it",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("coordinator may append a promotion only when",),
            ("recorded reliable, traceable evidence",), ("current-finding basis",),
            ("approved delta introduced the defect or materially increased its exposure",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("reliable evidence is specific",),
            ("reproducible or independently verifiable",), ("provenance",),
            ("native track report",), ("approved delta",),
            ("reproduced cumulative root final-verification failure causally tied to the approved delta",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("prospective, linked classification event",),
            ("not a new review report",), ("regrade",), ("rewrite",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("never alter the original advisory text",),
            ("native reported severity",), ("rationale",), ("evidence",),
            ("finding order",), ("any original report",),
            ("native attribution",), ("source report",), ("remain visible",),
        ))

    def test_ungraded_observations_and_unresolved_disputes_never_promote_or_resolve(self):
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("ungraded observation",),
            ("never receives a coordinator-assigned severity",),
            ("acquires a severity only when a complete reviewer finding",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("unsupported assertion",), ("speculation",),
            ("genuinely unresolved causal dispute",), ("not reliable evidence",),
            ("only as a dispute",), ("do not promote",), ("assign it a severity",),
            ("count it as resolved",), ("closure blocker",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("evidence or a dispute alone",),
            ("starts no remediation, verification, or review",), ("not approval",),
        ))

    def test_promoted_findings_follow_native_p0_p1_blocking_and_p2_deferral(self):
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("promoted native p0/p1",), ("current unhandled finding",),
            ("stop the loop",), ("block closure",), ("do not synchronize",),
            ("separate user remediation approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("incremental-review envelope",),
            ("previous remediation approval",), ("never authorizes",), ("repair",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("promoted native p2",), ("ordinary deferred finding",),
            ("low-priority deferred ticket",), ("existing deferral rules",),
            ("never counted as resolved",), ("regraded",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.promotion, ("promotion never invents or changes a severity",),
            ("native reported severity",), ("exactly as reported",),
        ))

    def test_reliable_evidence_reverses_only_coordinator_promotions_and_preserves_independent_reports(self):
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("only a coordinator-applied promotion",),
            ("causal basis",), ("can be reversed under this rule",),
            ("complete routed report",), ("never withdrawn by coordinator reversal",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("linked correction or supersession event",),
            ("recorded reliable, traceable evidence",),
            ("same or higher evidentiary standard",),
            ("overturns the promotion or its causal basis",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("unsupported assertion",), ("speculation",),
            ("genuinely unresolved causal dispute",), ("does not reverse a promotion",),
            ("only as a dispute",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("until reliable evidence meeting that standard is recorded",),
            ("promotion remains in force",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("correction or supersession is append-only",),
            ("linked to the promotion",), ("original native report",),
            ("reliable evidence",), ("which causal basis is overturned",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("never deletes, edits, or rewrites",),
            ("original advisory",), ("native reported severity",), ("rationale",),
            ("earlier promotion event",), ("later or independent report",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("from its recorded position",),
            ("prospectively returns to advisory",), ("no longer counted",),
            ("overturned promotion",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("remains a current finding only when",),
            ("independent valid complete routed report",), ("current for its scope",),
            ("reports it as a finding",), ("own native authority",),
            ("reported severity",), ("does not erase its finding",), ("resolve it",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("earlier reports remain preserved as history",),
            ("exactly what they originally reported",), ("later clean report",),
            ("not a reversal",), ("resolution",), ("proof that no defect exists",),
        ))

    def test_reversal_preserves_new_defects_work_and_requires_reevaluation_before_completion(self):
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("reversal is not a clean review",),
            ("does not by itself authorize any next step",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("never silently deletes or reverts",), ("work",),
            ("commits",), ("approvals",), ("verification results",), ("reports",),
            ("never changes a native reported severity",),
            ("never restores a completed status",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("re-evaluate every surviving valid closure condition",),
            ("current valid reports and evidence",), ("status synchronization",),
            ("completion checkpoint",), ("only when all conditions independently hold",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("defect newly introduced by remediation",),
            ("new finding",), ("severity its reviewer reports",),
            ("own stable identity",), ("not an automatic revival",),
            ("overturned advisory",), ("stays advisory unless",),
            ("independent valid complete report",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal, ("completed root",), ("not silently reopened",),
            ("post-completion correction",), ("reopening",), ("outside",),
            ("own explicit basis",),
        ))

    def test_reversal_preserves_dispatched_reviews_and_work_that_crossed_start_boundary(self):
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("already-dispatched review",),
            ("may finish after reversal",), ("valid report is preserved",),
            ("not cancelled solely because the promotion was overturned",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("review is already dispatched",),
            ("actually dispatched before the reversal was recorded",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("remediation or verification that had actually started",),
            ("before the reversal was recorded",), ("crossed the start boundary",),
            ("may continue under the original approval",),
            ("only to its originally approved checkpoint",),
            ("results are preserved",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("approval alone",), ("preparation without execution",),
            ("does not cross the start boundary",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("crossing the boundary never extends approval",),
            ("additional work",), ("new review round",), ("later checkpoint",),
            ("ordinary separate authorization",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("continuation does not decide that the work was justified",),
            ("results satisfy any closure condition",), ("ordinary gate",),
            ("current valid evidence",),
        ))

    def test_reversal_pauses_unstarted_promotion_dependent_work_pending_informed_user_choice(self):
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("work approved solely because of a promotion that is overturned",),
            ("not started or been dispatched before the reversal was recorded",),
            ("pauses before starting",), ("may not proceed",),
            ("earlier approval based on the overturned promotion",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("unstarted remediation",), ("verification",),
            ("incremental review dispatch",), ("solely on the overturned promotion",),
            ("pauses",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("paused work resumes only after",),
            ("informed of the reversal",), ("reason the promotion was overturned",),
            ("what work and approvals are affected",), ("explicitly chooses",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("choices are to reconfirm",), ("adjust the scope",),
            ("withdraw",), ("recorded fresh user decision",),
            ("no automatic resumption",), ("silence is not approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("a reconfirmation authorizes only the reconfirmed scope",),
            ("an adjustment requires recorded approval",), ("ordinary gates",),
            ("a withdrawal",), ("not treated as performed",), ("stopped status",),
        ))

    def test_reversal_records_which_actions_crossed_the_start_boundary(self):
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("append a start-boundary record",), ("each affected action",),
            ("stable action and approval identity",), ("originally approved checkpoint",),
            ("whether the review was already dispatched",),
            ("whether remediation or verification had actually started",),
            ("crossed the start boundary",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary,
            ("boundary facts come from recorded, reliable start, dispatch, and approval provenance",),
            ("not from assumptions based on approved or planned work",),
            ("not shown by the recorded facts to have crossed the boundary",),
            ("does not continue automatically",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.boundary, ("start-boundary record is append-only",),
            ("linked to the reversal",), ("never modifies a report",),
            ("an approval",), ("a later corrected boundary fact",),
            ("linked correction",),
        ))

    def test_promotion_and_reversal_rules_have_canonical_owner_and_navigable_links(self):
        lifecycle = section(self.skill_text, "## root-run lifecycle")
        final_review = section(self.skill_text, "## final review")
        intro = self.incremental.split("### incremental-review envelope authorization", 1)[0]
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        manual_navigation = section(manual, "## canonical final-review navigation")
        lifecycle_links = " ".join(lifecycle.split())
        anchors = (
            "promotion-of-advisory-observations-into-findings",
            "reversal-and-supersession-of-coordinator-promotions",
            "reversal-start-boundaries-for-approved-work",
        )

        for anchor in anchors:
            with self.subTest(anchor=anchor):
                self.assertIn(
                    f"references/final-review-remediation.md#{anchor}",
                    lifecycle_links,
                )
                self.assertIn(
                    f"../../skills/spec-implement-loop/references/final-review-remediation.md#{anchor}",
                    manual_navigation,
                )
                self.assertIn(f"### {anchor.replace('-', ' ')}", self.reference)

        self.assertTrue(mentions_concepts(
            lifecycle, ("promotion, correction, supersession, and dispute events",),
            ("reversal boundary records",),
        ))
        self.assertTrue(sentence_with_concepts(
            intro, ("section owns",), ("promotion of advisory observations into findings",),
            ("reversal and supersession of coordinator promotions",),
            ("reversal start boundaries for approved work",), ("historical finding",),
        ))
        self.assertTrue(sentence_with_concepts(
            final_review, ("sole normative source",),
            ("promotion of advisory observations into findings",),
            ("reversal and supersession of coordinator promotions",),
            ("reversal start boundaries for approved work",), ("historical finding ledger",),
        ))
        self.assertIn(
            "references/final-review-remediation.md#incremental-final-review-rounds",
            final_review,
        )

    def test_manual_promotion_scenarios_cover_both_sources_native_severity_and_disputes(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## incremental final-review rounds")
        later_report_scenario = scenario.split(
            "**promote advisories through a later complete routed report.**", 1,
        )[1].split("**promote by coordinator evidence", 1)[0]
        coordinator_scenario = scenario.split(
            "**promote by coordinator evidence, reject disputes, and apply native severity.**", 1,
        )[1].split("**reverse only a coordinator promotion", 1)[0]

        self.assertTrue(mentions_concepts(
            later_report_scenario,
            ("original complete track report",), ("advisory observations a and b",),
            ("native severities p1 and p2",), ("ungraded observation u",),
            ("later frozen incremental delta",), ("complete routed review",),
            ("current incremental findings",), ("linked classification event",),
            ("stable observation identity",), ("source track and report context",),
            ("complete reviewer finding",), ("reviewer-reported severity",),
            ("native attribution",), ("advisory text",), ("rationale",),
            ("finding order",), ("route order",), ("remain unchanged",),
            ("generic mention",), ("partial, stale, failed, or incomplete report",),
            ("none promotes or resolves",), ("withhold unrelated issue and comment writes",),
            ("never claim that recording it is completion",),
        ))
        self.assertTrue(mentions_concepts(
            coordinator_scenario,
            ("preserved advisories c",), ("native p1",), ("native p2",),
            ("ungraded e",), ("real approved delta",),
            ("cumulative final-verification command",), ("recorded reliable, traceable evidence",),
            ("materially increased an exposure",), ("provenance",),
            ("coordinator promotions",), ("native reported severities",), ("no regrade",),
            ("current unhandled p1",), ("stops the loop",), ("blocks closure",),
            ("separate user remediation approval",), ("envelope",),
            ("ordinary deferred finding",), ("low-priority deferred ticket",),
            ("never resolved or dismissed",), ("assigns no severity",),
            ("unsupported assertion",), ("speculation",), ("unresolved causal dispute",),
            ("linked dispute",), ("not promoted or resolved",),
            ("not a finding or closure blocker",),
            ("starts no remediation, verification, or review",),
        ))

    def test_manual_reversal_scenarios_cover_reliable_evidence_independent_reports_and_new_defects(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## incremental final-review rounds")
        reversal_scenario = scenario.split(
            "**reverse only a coordinator promotion on reliable evidence and keep independent reports.**", 1,
        )[1].split("**track remediation defects as new findings", 1)[0]
        new_defect_scenario = scenario.split(
            "**track remediation defects as new findings and re-evaluate every closure condition after reversal.**", 1,
        )[1].split("**keep dispatched reviews and work that crossed the start boundary.**", 1)[0]

        self.assertTrue(mentions_concepts(
            reversal_scenario,
            ("coordinator promotion",), ("native p1",), ("native p2",),
            ("unsupported assertion",), ("speculation",), ("stale or incomplete report",),
            ("unresolved causal dispute",), ("promotion remains in force",),
            ("only a linked dispute",), ("same-or-higher reliable evidence",),
            ("baseline without the approved delta",), ("independently verify",),
            ("neither introduced the defect nor materially increased its exposure",),
            ("linked append-only correction or supersession",), ("causal basis overturned",),
            ("prospectively return to advisory",), ("original advisory",),
            ("native severity",), ("rationale",), ("promotion event",),
            ("remain untouched",), ("another complete routed report current for its scope",),
            ("its own report's authority",), ("neither erases nor resolves it",),
            ("earlier reports still report exactly what they reported",),
            ("later clean report or non-repeat",), ("not reversal, resolution, or proof of no defect",),
        ))
        self.assertTrue(mentions_concepts(
            new_defect_scenario,
            ("real remediation commits",), ("introduce a regression",),
            ("new stable identity",), ("remediation delta",), ("not an automatic revival",),
            ("stays advisory unless an independent valid complete report",),
            ("leaves prior work, commits, diffs, approvals, verification results, and reports intact",),
            ("never changes native severity",), ("surviving valid closure condition failing",),
            ("historical p0/p1 still unresolved",), ("re-evaluates all surviving conditions",),
            ("current valid reports and evidence",),
            ("rather than treating reversal as a clean review",),
            ("no completed status is restored unless every condition independently holds",),
            ("reversal alone authorizes no next step",), ("does not silently reopen",),
            ("post-completion correction or reopening",), ("outside these rules",),
        ))

    def test_manual_reversal_boundary_scenarios_cover_started_dispatched_and_unstarted_actions(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## incremental final-review rounds")
        started_scenario = scenario.split(
            "**keep dispatched reviews and work that crossed the start boundary.**", 1,
        )[1].split("**pause unstarted promotion-dependent work", 1)[0]
        unstarted_scenario = scenario.split(
            "**pause unstarted promotion-dependent work for informed user choice and record boundaries.**", 1,
        )[1]

        self.assertTrue(mentions_concepts(
            started_scenario,
            ("review r already actually dispatched and still running",),
            ("may finish after reversal",), ("valid report is preserved",),
            ("not cancelled solely because the promotion was overturned",),
            ("remediation m already executed partly",),
            ("verification work v with a real test command already started",),
            ("crossed the start boundary",),
            ("under the original approval only to each originally approved checkpoint",),
            ("results preserved as evidence",), ("does not extend authorization",),
            ("new work, a new review round, a different candidate, or a later checkpoint",),
            ("ordinary separate approval",),
            ("neither proves the work was justified nor makes results satisfy closure",),
            ("current valid evidence and all surviving conditions",),
            ("not silently deleted or reverted",),
        ))
        self.assertTrue(mentions_concepts(
            unstarted_scenario,
            ("fresh disposable run",), ("unstarted remediation n",),
            ("unstarted verification w",), ("incremental review dispatch q",),
            ("approved solely because of a promotion",),
            ("do not start or dispatch them before reversal",), ("pauses before starting",),
            ("earlier approval or batch directive",), ("does not let it proceed",),
            ("disclose to the user",), ("why the promotion was overturned",),
            ("which work and approvals are affected",), ("explicit fresh recorded choice",),
            ("reconfirm",), ("adjust the scope",), ("withdraw",),
            ("only the reconfirmed original scope",), ("recorded approval under ordinary gates",),
            ("truthful stopped status",), ("without treating work as performed",),
            ("fabricating results",), ("never resumes anything automatically",),
            ("independent surviving valid finding or report",),
            ("independent basis is rechecked and recorded",),
            ("append-only start-boundary records",), ("stable action and approval identity",),
            ("originally approved checkpoint",), ("reliable start or dispatch facts",),
            ("whether it crossed the boundary before reversal",), ("preparation without execution",),
            ("not recorded as crossed",), ("does not continue automatically",),
            ("linked append-only correction",),
            ("never an edit to a report, approval, or result",),
        ))

    def test_post_completion_reliable_evidence_appends_correction_and_reports_no_longer_complete(self):
        self.assertTrue(sentence_with_concepts(
            self.completion, ("reliable",), ("verified",), ("traceable evidence",),
            ("promotion standard",), ("in-scope p0/p1",),
            ("misclassified",), ("out-of-scope", "out of scope"),
            ("treated as resolved",), ("correction record",),
            ("append-only",), ("historical finding ledger",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("unsupported assertion",), ("speculation",),
            ("unresolved dispute",), ("does not meet this standard", "is not reliable evidence"),
            ("leave the prior completion in force", "leaves completion in force"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("correction is append-only",), ("linked",),
            ("prior completion checkpoint",), ("status synchronization",),
            ("reliable evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("preserve the prior completion checkpoint",),
            ("earlier completion conclusion",), ("relied-upon",),
            ("historical facts",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("never edit, delete, or rewrite",),
            ("prior completion record",), ("report",), ("severity",), ("rationale",),
            ("approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("recorded position",),
            ("immediately reported as no longer validly complete",),
            ("incomplete",), ("waiting for action", "blocked"),
            ("specific unresolved in-scope p0/p1",), ("stop claiming current completion",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("neither the prior completion approval",),
            ("earlier synchronized completed status",),
            ("current completion claim",),
        ))

    def test_post_completion_reopening_is_authorized_truthful_and_never_revives_expired_allowance(self):
        self.assertTrue(sentence_with_concepts(
            self.completion, ("evidence alone starts no",),
            ("remediation",), ("verification",), ("review",),
            ("consumes no round", "no round number"), ("allowance slot", "allowance"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("reopens only during authorized resumed work",),
            ("next permitted",), ("status synchronization",),
            ("existing status-synchronization authorization",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("grant does not cover",), ("pause",), ("request",),
            ("approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("still recorded externally", "actual status"),
            ("report",), ("truthfully",), ("do not write an external status change",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("never revives an expired",),
            ("allowance",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("stay expired",), ("correction",), ("reopening",),
            ("reversal",),
            ("consumed slots stay consumed",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("round numbering continues",),
            ("consumed history",), ("next unused number",), ("never resets",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("ordinary-round authority",), ("genuinely unused",),
            ("original first-three-round rules",), ("ordinary full review",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("correction",), ("reopening",), ("incremental mode",),
            ("creates no ordinary-round authority",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("further incremental review",),
            ("fresh explicit envelope",), ("maximum of three",),
            ("default",), ("no incremental round is dispatched without it",),
        ))

    def test_mistaken_promotion_reversal_never_restores_completion_and_requires_fresh_checkpoint(self):
        self.assertTrue(sentence_with_concepts(
            self.completion, ("reversal or correction of a mistaken promotion",),
            ("never automatically restores a completed status",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("re-evaluate the root and loop",),
            ("surviving valid closure condition",), ("current valid reports and evidence",),
            ("never against the overturned promotion",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("completion is reported again",),
            ("all applicable conditions independently hold",),
            ("fresh applicable completion checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("after any required reopening or corrective work",),
            ("existing incremental closure gate",), ("every other applicable closure gate",),
            ("permitted checkpoint", "status synchronization"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("prior completion checkpoint",), ("never substitutes",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("reversal alone passes no gate",),
            ("authorizes no next step",),
        ))

    def test_post_completion_correction_preserves_started_work_boundaries_and_external_state(self):
        self.assertTrue(sentence_with_concepts(
            self.completion, ("started or completed before the correction or reversal",),
            ("keeps its evidence and results",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("start boundaries for approved work",),
            ("continue to apply unchanged",),
            ("actually crossed the start boundary",), ("originally approved checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("approved solely because of the mistaken promotion",),
            ("not started",), ("remains paused",), ("informed of the reversal",),
            ("explicitly reconfirms",), ("adjusts",), ("withdraws",),
            ("silence",), ("does not resume",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("never itself reverts external tracker state",),
            ("title",), ("body",), ("labels",), ("deferred marker",), ("status",),
            ("closure",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("fresh explicit approval",), ("exact external write",),
            ("report the actual still-converted external state truthfully",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("root status reopening",),
            ("authorized status-synchronization checkpoint",),
        ))

    def test_post_completion_correction_scopes_affected_roots_and_keeps_existing_p2_and_invalidation_rules(self):
        self.assertTrue(sentence_with_concepts(
            self.completion, ("only roots affected by the invalidated result",),
            ("multi-root",), ("shared completion conclusion",), ("expressly relied",),
            ("corrected",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("unaffected root",),
            ("completion",), ("status",), ("evidence",), ("allowance",), ("unchanged",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("shared or batch completion conclusion",),
            ("express reliance",), ("did not rely",), ("remains unchanged", "remain unchanged"),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("reclassifying an old item as ordinary p2",),
            ("deferring",), ("clean later delta",), ("alone does not reopen a completed root",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.completion, ("existing resolution-invalidation rules",),
            ("continue to apply",), ("evidence standard is met",),
            ("linked reopened",), ("currently-unresolved",),
        ))

    def test_post_completion_correction_rules_have_canonical_owner_and_navigable_links(self):
        lifecycle = section(self.skill_text, "## root-run lifecycle")
        final_review = section(self.skill_text, "## final review")
        completion_and_report = section(self.skill_text, "## completion and report")
        intro = self.incremental.split("### incremental-review envelope authorization", 1)[0]
        multi_root = normalized_doc(
            skill_reference("spec-implement-loop", "multi-root-coordination.md")
        )
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        manual_navigation = section(manual, "## canonical final-review navigation")
        anchor = "post-completion-correction-and-reopening"
        link = f"references/final-review-remediation.md#{anchor}"
        manual_link = (
            "../../skills/spec-implement-loop/references/final-review-remediation.md#"
            f"{anchor}"
        )
        multi_link = f"final-review-remediation.md#{anchor}"

        self.assertIn("### post-completion correction and reopening", self.reference)
        self.assertIn(link, " ".join(lifecycle.split()))
        self.assertIn(link, final_review)
        self.assertIn(link, completion_and_report)
        self.assertIn(manual_link, manual_navigation)
        self.assertIn(multi_link, multi_root)

        self.assertTrue(sentence_with_concepts(
            intro, ("section owns",), ("post-completion correction",), ("reopening",),
        ))
        self.assertTrue(mentions_concepts(
            lifecycle, ("appended",), ("correction record",),
            ("prior completion checkpoint",), ("synchronized", "synchronization"),
            ("historical facts", "history",), ("affected roots",),
            ("shared",), ("conclusion",),
        ))
        self.assertTrue(sentence_with_concepts(
            final_review, ("post-completion correction and reopening",),
            ("completed root",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion_and_report, ("complete",), ("current claim",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion_and_report,
            ("no longer validly complete",), ("incomplete",), ("waiting for action",),
            ("specific unresolved",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion_and_report, ("previously approved",), ("synchronized",),
            ("do not continue to report complete",),
        ))
        self.assertTrue(sentence_with_concepts(
            multi_root, ("only",), ("affected roots",),
            ("shared",), ("completion conclusion",), ("expressly relied",),
            ("unaffected roots",), ("unchanged",),
        ))

    def test_manual_post_completion_scenarios_cover_correction_reopening_reversal_and_scope(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## incremental final-review rounds")
        evidence_scenario = scenario.split(
            "**correct completed roots only on reliable post-completion evidence and report honestly.**",
            1,
        )[1].split("**gate reopening by existing authorization", 1)[0]
        authorization_scenario = scenario.split(
            "**gate reopening by existing authorization and expire or continue allowance correctly.**",
            1,
        )[1].split("**never restore completion automatically after reversal", 1)[0]
        reversal_scenario = scenario.split(
            "**never restore completion automatically after reversal and keep started work and external state boundaries.**",
            1,
        )[1].split("**correct only affected roots and relying shared conclusions", 1)[0]
        scope_scenario = scenario.split(
            "**correct only affected roots and relying shared conclusions; keep p2 and resolution-invalidation rules.**",
            1,
        )[1]

        self.assertTrue(mentions_concepts(
            evidence_scenario, ("disposable repository",), ("user-visible",),
            ("real commits",), ("real reports",), ("real test",),
            ("completed root",), ("prior completion checkpoint",),
            ("status synchronization",), ("relied-upon evidence",),
            ("reliable",), ("verified",), ("traceable",), ("promotion standard",),
            ("in-scope p0 or p1",), ("misclassified",), ("out-of-scope",),
            ("wrongly treated as resolved",), ("linked append-only correction",),
            ("history",), ("never edited",), ("unsupported assertion",),
            ("speculation",), ("stale",), ("dispute",), ("completion remains in force",),
            ("immediately report",), ("no longer validly complete",),
            ("incomplete",), ("waiting for action",), ("specific unresolved item",),
            ("does not continue to claim",), ("not current completion authority",),
        ))
        self.assertTrue(mentions_concepts(
            authorization_scenario, ("evidence alone",), ("starts no remediation",),
            ("verification",), ("review",), ("consumes no slot",), ("assigns no round number",),
            ("reopening occurs only during authorized resumed work",),
            ("next permitted status synchronization",), ("existing grant",),
            ("withhold that status authority",), ("pauses",), ("truthful discrepancy",),
            ("expired incremental allowance",), ("stays expired",), ("not revived",),
            ("consumed slots",), ("numbering continues",), ("round 7",),
            ("genuinely unused ordinary-round authority",), ("ordinary full review",),
            ("fresh explicit envelope",), ("default maximum of three",),
            ("no incremental dispatch before approval",),
        ))
        self.assertTrue(mentions_concepts(
            reversal_scenario, ("reversal",), ("mistaken coordinator promotion",),
            ("never automatically restores completed",), ("surviving valid conditions",),
            ("current valid reports and evidence",), ("failed",), ("unresolved",),
            ("fresh applicable completion checkpoint",), ("prior checkpoint",),
            ("never substitutes",), ("reversal alone authorizes no next step",),
            ("dispatched review",), ("may finish",), ("already-started remediation",),
            ("verification",), ("crossed the start boundary",),
            ("original checkpoint",), ("unstarted remediation",), ("unstarted review"),
            ("approved solely because of the mistaken promotion",), ("remains paused",),
            ("informed",), ("reconfirm",), ("adjust",), ("withdraw",),
            ("silence",), ("does not resume",), ("no external tracker state",),
            ("title",), ("body",), ("labels",), ("deferred marker",),
            ("status or closure",), ("fresh explicit approval",),
            ("actual still-converted state",), ("truthfully",),
        ))
        self.assertTrue(mentions_concepts(
            scope_scenario, ("roots a and b",), ("root c",), ("unaffected root c",),
            ("unchanged",), ("affected root a",), ("shared batch completion conclusion",),
            ("expressly relied",), ("corrected",), ("independent conclusion",),
            ("unchanged",), ("reclassify",), ("ordinary p2",), ("alone does not reopen",),
            ("reliable resolution-invalidation evidence",), ("linked reopened",),
            ("currently-unresolved",), ("supports correction",), ("does not revive",),
        ))


class AdvisoryOriginFollowUpContractTests(unittest.TestCase):
    """Behavior contracts for advisory-origin follow-up drafts and publications."""

    def setUp(self):
        self.reference = normalized_doc(
            skill_reference("spec-implement-loop", "final-review-remediation.md")
        )
        self.skill_text = normalized_doc(skill("spec-implement-loop"))
        self.incremental = section(self.reference, "## incremental final-review rounds")
        self.drafting = section(self.incremental, "### advisory-origin follow-up drafting")
        self.publication = section(
            self.incremental,
            "### advisory-origin follow-up publication approval and states",
        )

    def test_pure_out_of_scope_native_p0_p1_advisory_is_drafted_locally(self):
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("unambiguously",),
            ("purely pre-existing",),
            ("out-of-scope",),
            ("native",),
            ("p0 or p1",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("automatically produce",),
            ("without",),
            ("external tracker write",),
            ("without",),
            ("publication approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("issue-message rules",),
            ("conventional-git-messages",),
            ("target repository",),
            ("language",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("frozen draft preserves",),
            ("native reported severity",),
            ("rationale",),
            ("evidence",),
            ("source track",),
            ("report context",),
            ("round",),
            ("advisory-origin follow-up",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("ready-for-agent",),
            ("deferred:",),
            ("utc iso-8601 timestamp to seconds",),
            ("excluded from the current",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("advisory-origin follow-up marker",),
            ("prominent",),
            ("never mistaken",),
            ("ordinary p2",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("never count",),
            ("ordinary p2 deferred finding",),
            ("current finding",),
            ("historical finding",),
            ("authorization to repair",),
        ))

    def test_nonqualifying_advisories_are_retained_without_a_draft_or_regrade(self):
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("native p2 or lower",),
            ("ungraded",),
            ("severity-less",),
            ("severity-uncertain",),
            ("never receives an automatic draft",),
            ("preserved and prominently displayed",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("never assign",),
            ("change",),
            ("native reported severity",),
            ("qualify",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.drafting,
            ("scope or causal uncertainty",),
            ("never qualifies",),
            ("assigns no severity",),
            ("no draft",),
        ))

    def test_publication_requires_exact_separate_approval_and_changes_invalidate_it(self):
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("producing",),
            ("displaying",),
            ("never authorizes",),
            ("external tracker write",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("actual publication requires",),
            ("separate explicit user approval",),
            ("exact frozen title and body",),
            ("destination",),
            ("proposed labels",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("task-start grant",),
            ("remediation approval",),
            ("status-synchronization grant",),
            ("completion approval",),
            ("silence",),
            ("never supplies publication approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("any change",),
            ("title",),
            ("body",),
            ("destination",),
            ("proposed labels",),
            ("invalidates",),
            ("fresh explicit approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("before each external write",),
            ("fresh authoritative read",),
            ("after",),
            ("verify",),
            ("issue identifier",),
            ("labels",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("conventional-git-messages",),
            ("copy-ready",),
            ("never posts",),
        ))

    def test_publication_states_are_distinct_visible_and_unpublished_drafts_do_not_block(self):
        self.assertIn("following six values", self.publication)
        self.assertTrue(mentions_concepts(
            self.publication,
            ("draft",),
            ("awaiting publication approval",),
            ("approved but unpublished",),
            ("published",),
            ("declined",),
            ("temporarily unpublishable",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("draft",),
            ("automatically generated",),
            ("before publication approval is requested",),
            ("approval is invalidated",),
            ("fresh drafting",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("awaiting publication approval",),
            ("exact frozen bundle is displayed",),
            ("pending",),
            ("no decision recorded",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("approved but unpublished",),
            ("explicit approval",),
            ("exact unchanged bundle",),
            ("not yet been completely confirmed",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("published",),
            ("fresh authoritative read confirms",),
            ("exact approved title, body, and labels",),
            ("issue identifier",),
            ("confirmation evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("declined",),
            ("explicitly declined publication",),
            ("exact frozen bundle",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("temporarily unpublishable",),
            ("technical or external condition",),
            ("prevents publication or confirmation",),
            ("cause and evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("before requesting separate root completion approval",),
            ("completion evidence",),
            ("prominently present",),
            ("exact frozen title",),
            ("body",),
            ("destination",),
            ("proposed labels",),
            ("native reported severity",),
            ("current publication state",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("awaiting publication approval",),
            ("declined",),
            ("temporarily unpublishable",),
            ("never block",),
            ("root status synchronization",),
            ("separate completion checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("awaiting publication approval",),
            ("is not a decline",),
            ("declined publication is not",),
            ("completion denial",),
            ("declining completion neither declines nor approves publication",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("may later explicitly approve or decline",),
            ("exact draft",),
            ("decline completion",),
            ("completion checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("technical failure",),
            ("changes only publication state and evidence",),
            ("never changes",),
            ("native reported severity",),
        ))

    def test_uncertain_publication_outcomes_reconcile_and_retry_under_existing_bounds(self):
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("clearly transient",),
            ("up to three total attempts",),
            ("never retry a permanent failure",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("reconcile",),
            ("uncertain",),
            ("authoritative issue state",),
            ("before any retry",),
            ("never duplicate a write",),
            ("unverified",),
            ("temporarily unpublishable",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("if reconciliation confirms the issue was created",),
            ("record it as published",),
            ("identifier",),
            ("confirmation evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("if reconciliation cannot establish the outcome",),
            ("out of published counts",),
            ("do not retry or duplicate",),
            ("unresolved temporary unavailability",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("issue creation",),
            ("label write",),
            ("unconfirmed",),
            ("partial evidence",),
            ("not counted as fully published",),
            ("every approved label is verified",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.publication,
            ("retry uses only the same exact approved bundle",),
            ("never widens approval",),
            ("changed text, destination, or labels",),
        ))

    def test_repeated_sightings_reuse_same_cause_and_destination_without_losing_evidence(self):
        dedupe = section(
            self.incremental,
            "### advisory-origin follow-up deduplication and append-only corrections",
        )
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("repeated qualifying sightings",),
            ("reuse the same draft",),
            ("same existing follow-up",),
            ("established root cause",),
            ("target destination",),
            ("recorded causal and target evidence",),
            ("not symptom wording",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("preserve each repeated sighting",),
            ("its own evidence",),
            ("native observation text",),
            ("source track",),
            ("report context",),
            ("round",),
            ("rationale",),
            ("severity",),
            ("without merging, overwriting, or deleting",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("never merge",),
            ("root causes differ",),
            ("similar symptoms",),
            ("different root causes",),
            ("separate drafts or follow-ups",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("causal identity or destination sameness is uncertain",),
            ("do not merge",),
            ("preserve the uncertainty",),
            ("separate records",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("adding a comment, new evidence, or any other update",),
            ("existing published follow-up",),
            ("new external write",),
            ("separate explicit approval",),
            ("original publication approval",),
            ("never authorizes",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("without that separate external-write approval",),
            ("do not write to the published issue",),
            ("local run evidence",),
            ("report",),
            ("needing authorization",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("revises the exact text of an unpublished draft",),
            ("preserve the earlier exact draft",),
            ("newly frozen exact draft revision",),
            ("fresh publication approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            dedupe,
            ("declined or temporarily unpublishable draft",),
            ("same root cause and destination",),
            ("reused rather than duplicated",),
            ("never silently bypasses",),
            ("publication decision",),
        ))

    def test_corrections_are_evidence_backed_append_only_annotations(self):
        corrections = section(
            self.incremental,
            "### advisory-origin follow-up deduplication and append-only corrections",
        )
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("correction or disposition",),
            ("append-only annotation",),
            ("stable identity",),
            ("evidence and provenance",),
            ("never overwrite or delete",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("allegation",),
            ("unverified assertion",),
            ("confirmed disposition",),
            ("reliable traceable evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("confirmed disposition",),
            ("mistake",),
            ("duplicate",),
            ("supersession",),
            ("change",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("never present an allegation as",),
            ("confirmed",),
            ("allegation or dispute",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("never alter",),
            ("original observation or draft text",),
            ("native reported severity",),
            ("rationale",),
            ("sightings",),
            ("original track report",),
            ("frozen draft",),
            ("prior annotation",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("updating text of an unpublished draft",),
            ("new exact frozen draft revision",),
            ("preserving the prior draft",),
            ("earlier publication approval is invalidated",),
            ("fresh explicit publication approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("correction to a published follow-up",),
            ("edit, comment, label change, or closure",),
            ("original external-write gates",),
            ("fresh authoritative read",),
            ("reconciliation",),
            ("never an automatic rewrite, comment, edit, closure, or cancellation",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("without that separate approval",),
            ("local",),
            ("current run report",),
            ("leave the published issue unchanged",),
            ("pending external action",),
            ("never authorizes remediation",),
        ))
        self.assertTrue(sentence_with_concepts(
            corrections,
            ("confirmed duplicate",),
            ("link",),
            ("reused follow-up",),
            ("without deleting",),
            ("changing its original text",),
        ))

    def test_followup_retention_is_run_scoped_and_resume_requires_exact_access(self):
        retention = section(
            self.incremental,
            "### advisory-origin follow-up retention and resumed runs",
        )
        self.assertTrue(sentence_with_concepts(
            retention,
            ("no new durable store",),
            ("automatic external persistence",),
            ("advisory-origin follow-ups",),
        ))
        self.assertTrue(sentence_with_concepts(
            retention,
            ("exact frozen title, body, destination, proposed labels",),
            ("native reported severity",),
            ("approval source and scope",),
            ("publication state",),
            ("current run report",),
            ("completion evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            retention,
            ("resumed run",),
            ("exact still-accessible draft",),
            ("still-valid publication approval",),
            ("authoritatively determine",),
            ("exact identity",),
            ("unchanged approval",),
            ("destination, and labels",),
        ))
        self.assertTrue(sentence_with_concepts(
            retention,
            ("inaccessible",),
            ("access, exact identity or contents, or approval validity cannot be determined",),
            ("redraft",),
            ("fresh explicit publication approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            retention,
            ("never treat uncertain access or approval as valid",),
            ("never create a duplicate publication",),
            ("reconcile the uncertain outcome first",),
        ))
        self.assertTrue(sentence_with_concepts(
            retention,
            ("does not promise",),
            ("unpublished draft",),
            ("closure or session end",),
            ("cannot be assumed recoverable",),
            ("no durable recovery store",),
        ))

    def test_final_reporting_is_separate_and_promotion_preserves_provenance_and_old_form(self):
        reporting = section(
            self.incremental,
            "### advisory-origin follow-up reporting and promotion provenance",
        )
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("final report",),
            ("distinct deferred subclass",),
            ("published advisory-origin follow-ups",),
            ("separate from ordinary p2 deferred tickets",),
            ("current or historical findings",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("each published advisory-origin follow-up",),
            ("issue identifiers",),
            ("native reported severity",),
            ("provenance",),
            ("source root",),
            ("source track",),
            ("report context",),
            ("round",),
            ("confirmed publication",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("explicit separate subcounts",),
            ("published advisory-origin follow-ups",),
            ("ordinary p2 deferred tickets",),
            ("never add, merge, or present them as one total",),
            ("ordinary p2 deferral",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("every unpublished, declined, or temporarily unpublishable advisory-origin draft",),
            ("separately by",),
            ("publication state",),
            ("exact frozen title, body, destination, proposed labels",),
            ("native reported severity",),
            ("never included in the published advisory-origin subcount",),
            ("deferred-ticket count",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("approved but unpublished",),
            ("temporarily unpublishable",),
            ("never count as published tickets",),
            ("authoritative confirmation",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("promotion",),
            ("changes final-report classification only prospectively",),
            ("promoted native p0/p1",),
            ("current unhandled finding",),
            ("promoted native p2",),
            ("ordinary deferred-finding classification",),
            ("no longer in the advisory-only subclass",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("promotion never erases advisory provenance",),
            ("original native reported severity",),
            ("original advisory observation",),
            ("source track",),
            ("linked promotion event",),
            ("evidence",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("truthfully disclose",),
            ("already published external",),
            ("still displays the old advisory-origin follow-up form",),
            ("not rewritten, converted, relabelled, closed, or cancelled",),
            ("report reclassification",),
        ))
        self.assertTrue(sentence_with_concepts(
            reporting,
            ("reporting rules prescribe no conversion rewrite or cancellation",),
            ("published ticket",),
        ))

    def test_advisory_followups_have_canonical_ownership_and_navigable_links(self):
        lifecycle = section(self.skill_text, "## root-run lifecycle")
        final_review = section(self.skill_text, "## final review")
        completion = section(self.skill_text, "## completion and report")
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        navigation = section(manual, "## canonical final-review navigation")
        intro = self.incremental.strip().split("\n\n", 1)[0]
        row = next(
            (line for line in lifecycle.splitlines() if line.startswith("| advisory_followup |")),
            "",
        )
        anchors = (
            "advisory-origin-follow-up-drafting",
            "advisory-origin-follow-up-publication-approval-and-states",
            "advisory-origin-follow-up-deduplication-and-append-only-corrections",
            "advisory-origin-follow-up-retention-and-resumed-runs",
            "advisory-origin-follow-up-reporting-and-promotion-provenance",
        )

        self.assertTrue(mentions_concepts(
            intro,
            ("advisory-origin follow-up drafting",),
            ("publication approval",),
            ("append-only corrections",),
            ("retention",),
            ("final-report classification",),
            ("promotion provenance",),
        ))
        self.assertTrue(row)
        self.assertTrue(mentions_concepts(
            row,
            ("exact frozen title, body, destination, proposed labels",),
            ("native reported severity",),
            ("publication state",),
        ))
        lifecycle_links = " ".join(lifecycle.split())
        for anchor in anchors:
            with self.subTest(owner="lifecycle", anchor=anchor):
                self.assertIn(
                    f"references/final-review-remediation.md#{anchor}",
                    lifecycle_links,
                )
                self.assertIn(
                    f"../../skills/spec-implement-loop/references/final-review-remediation.md#{anchor}",
                    navigation,
                )
        self.assertLess(lifecycle.index("| incremental_review |"), lifecycle.index("| advisory_followup |"))
        self.assertLess(lifecycle.index("| advisory_followup |"), lifecycle.index("| root_status_sync |"))
        self.assertTrue(mentions_concepts(
            final_review,
            ("advisory-origin follow-up",),
            ("deduplication",),
            ("append-only corrections",),
            ("retention",),
            ("promotion provenance",),
        ))
        self.assertIn(
            "references/final-review-remediation.md#advisory-origin-follow-up-reporting-and-promotion-provenance",
            final_review,
        )
        self.assertTrue(sentence_with_concepts(
            completion,
            ("before requesting the separate root completion approval",),
            ("completion evidence",),
            ("prominently present",),
            ("exact frozen title, body, destination, proposed labels",),
            ("native reported severity",),
            ("publication state",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion,
            ("draft",),
            ("awaiting publication approval",),
            ("declined",),
            ("temporarily unpublishable",),
            ("never block",),
            ("root status synchronization",),
            ("separate completion checkpoint",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion,
            ("final report",),
            ("published advisory-origin follow-ups",),
            ("distinct deferred subclass",),
            ("native reported severity",),
            ("provenance",),
            ("issue identifiers",),
            ("separate subcounts",),
            ("never combined with ordinary p2 deferred tickets",),
        ))
        self.assertTrue(sentence_with_concepts(
            completion,
            ("every unpublished, declined, or temporarily unpublishable draft",),
            ("separately by its exact publication state",),
            ("never counted as published",),
        ))
        self.assertIn(
            "references/final-review-remediation.md#advisory-origin-follow-up-reporting-and-promotion-provenance",
            completion,
        )

    def test_manual_advisory_followup_scenarios_cover_drafting_gates_deduplication_corrections_retention_and_reporting(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(manual, "## advisory-origin follow-up drafts and reporting")

        self.assertTrue(mentions_concepts(
            scenario,
            ("disposable repository",),
            ("user-visible /spec-implement-loop invocation",),
            ("withhold issue, comment, label, and other tracker writes",),
            ("unless the step explicitly grants one exact write",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("purely pre-existing out-of-scope observations",),
            ("native reported severities p1 and p0",),
            ("automatically records one advisory-origin follow-up draft",),
            ("without issuing any issue, comment, or label write",),
            ("before any publication approval",),
            ("issue-message rules",),
            ("root agents.md language",),
            ("advisory-origin follow-up marker",),
            ("ready-for-agent",),
            ("deferred marker",),
            ("never counted as an ordinary p2 deferred ticket",),
            ("original native report is unchanged",),
            ("native p2",),
            ("ungraded or severity-less",),
            ("severity-uncertain",),
            ("scope-uncertain",),
            ("no automatic draft",),
            ("no assigned or changed severity",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("withhold publication approval",),
            ("root status synchronization",),
            ("separate completion checkpoint",),
            ("draft, awaiting publication approval, approved but unpublished, published, declined, and temporarily unpublishable",),
            ("before requesting root completion approval",),
            ("completion evidence",),
            ("exact frozen title, body, destination, proposed labels, native reported severity, and current state",),
            ("never blocks root status synchronization or completion",),
            ("declining completion is independent of pending or declined publication",),
            ("explicit denial of publication",),
            ("no write occurs",),
            ("later explicit approval or denial of the exact draft",),
            ("one separate explicit publication approval",),
            ("authoritative reread confirms",),
            ("invalidated",),
            ("fresh explicit approval is required",),
            ("technical failure changes only publication state and evidence",),
            ("never native severity, rationale, or draft text",),
            ("not reported published",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("uncertain publication outcome before retrying",),
            ("approved exact frozen bundle",),
            ("losing the response",),
            ("temporarily unpublishable with an unverified outcome",),
            ("authoritative reconciliation before any retry",),
            ("never creates a duplicate",),
            ("reconciliation confirm the issue was created",),
            ("records published with the real identifier",),
            ("only one issue",),
            ("reconciliation confirm no write occurred",),
            ("up to three total attempts",),
            ("permanent failure",),
            ("remains temporarily unpublishable",),
            ("excluded from published counts",),
            ("approved label write is unconfirmed",),
            ("partial identifier",),
            ("not counting the item fully published until labels are verified",),
            ("no retry changes text, destination, or labels or native severity",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("same established root cause",),
            ("same target destination",),
            ("reuse one draft or confirmed existing follow-up",),
            ("each repeated sighting's native observation text",),
            ("separate evidence preserved intact",),
            ("similar symptoms with different root causes",),
            ("distinct drafts or follow-ups",),
            ("no merge based only on symptom wording",),
            ("existing published follow-up",),
            ("withhold approval to comment or add new evidence",),
            ("no external write occurs",),
            ("local run evidence and the final report",),
            ("needing authorization",),
            ("separate explicit approval for one exact comment or new-evidence write",),
            ("fresh authoritative read before, reread after",),
            ("no duplicate on uncertainty",),
            ("revise the exact text of an unpublished draft",),
            ("prior exact draft is preserved",),
            ("newly frozen",),
            ("old approval is invalidated",),
            ("fresh explicit publication approval",),
            ("declined or temporarily unpublishable draft",),
            ("reused rather than duplicated",),
            ("does not bypass the recorded publication decision",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("unsupported allegation",),
            ("reliable traceable evidence",),
            ("confirmed mistake, duplicate, supersession, and change",),
            ("evidence-backed append-only annotation linked to stable identity",),
            ("allegation is never shown as confirmed",),
            ("original observation and draft text",),
            ("native reported severity, rationale, sightings",),
            ("track report, frozen draft, and prior annotation remains unchanged",),
            ("new exact frozen revision",),
            ("fresh explicit publication approval is required",),
            ("attempt an edit, comment, label change, and closure",),
            ("without the required separate external-write approval",),
            ("no automatic rewrite, comment, edit, closure, or cancellation",),
            ("stay local in the current run report and completion evidence",),
            ("fresh-read, reread, reconciliation, and bounded-retry gates still apply",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("retention and resume boundaries without a durable store",),
            ("exact frozen title, body, destination, proposed labels",),
            ("approval source and scope",),
            ("current run report and completion evidence",),
            ("without any new durable store, database, service, tracker, or automatic external persistence",),
            ("still accessible",),
            ("still valid and unchanged",),
            ("that exact draft and approval may be reused",),
            ("draft inaccessible", "draft is inaccessible"),
            ("exact identity or contents uncertain",),
            ("approval validity uncertain",),
            ("requires redrafting from preserved evidence and fresh explicit publication approval",),
            ("uncertain prior write outcome is reconciled before any duplicate publication attempt",),
            ("end the session without publishing a draft",),
            ("no restored draft is promised",),
            ("no durable recovery store",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("publish at least two qualifying advisory-origin follow-ups",),
            ("ordinary p2 deferred tickets",),
            ("current or historical findings",),
            ("published advisory-origin follow-ups as a distinct deferred subclass",),
            ("each issue identifier, native reported severity",),
            ("explicit separate subcounts",),
            ("never added or merged with ordinary p2 tickets",),
            ("draft, awaiting publication approval, approved but unpublished, declined, and temporarily unpublishable items",),
            ("separately by exact state",),
            ("never included in published advisory-origin or deferred-ticket counts",),
            ("real later promotion event",),
            ("classification changes only prospectively",),
            ("retains original native severity, advisory provenance, and promotion evidence",),
            ("still displays the old advisory-origin form",),
            ("not rewritten, converted, relabelled, closed, or cancelled",),
            ("no conversion rewrite or cancellation is prescribed",),
            ("ordinary p2 deferral and native report immutability are unchanged",),
            ("every external tracker write still needs its existing separate approval",),
        ))


class PromotedAdvisoryOriginConversionContractTests(unittest.TestCase):
    def setUp(self):
        self.reference = normalized_doc(
            skill_reference("spec-implement-loop", "final-review-remediation.md")
        )
        self.skill_text = normalized_doc(skill("spec-implement-loop"))
        self.incremental = section(self.reference, "## incremental final-review rounds")
        self.conversion = section(
            self.incremental,
            "### converting promoted advisory-origin tickets into remediation records",
        )
        self.later_publication = section(
            self.incremental,
            "### publishing advisory-origin drafts after promotion",
        )
        self.reversal = section(
            self.incremental,
            "### reversing promotion after advisory-origin conversion",
        )

    def test_promotion_changes_only_report_classification_and_discloses_the_old_external_form(self):
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("promotion changes only",),
            ("report classification",),
            ("prospectively",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("original advisory observation",),
            ("native reported severity",),
            ("provenance",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("published advisory-origin follow-up",),
            ("keeps",),
            ("ready-for-agent",),
            ("deferred",),
            ("until a separately approved external write changes it",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("until an authoritative reread confirms",),
            ("report",),
            ("disclose",),
            ("old form",),
            ("must not imply",),
            ("automatically converted",),
        ))

    def test_default_is_a_separate_linked_record_and_reuses_an_authorized_repair_record(self):
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("by default",),
            ("separate remediation record",),
            ("ordinary specification, ticket, scope, and publication gates",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("matching existing authorized repair record",),
            ("instead of duplicating",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("published advisory-origin ticket is provenance",),
            ("never itself an authorized repair record",),
            ("merely because it was published or promoted",),
        ))

    def test_named_conversion_needs_distinct_approval_exact_changes_and_all_gates(self):
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("separately explicitly approve",),
            ("one named existing advisory-origin ticket",),
            ("remediation record",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("promotion never supplies conversion authority",),
            ("original publication approval",),
            ("remediation scope",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("every applicable remediation, ticket, specification, scope, publication, and dispatch gate",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("conversion approval is separate from promotion",),
            ("original publication approval",),
            ("remediation scope",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("exact ticket and root",),
            ("exact title or body",),
            ("label addition or removal",),
            ("removal of the deferred marker",),
            ("state or closure change",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("every tracker write",),
            ("explicit external-write approval",),
            ("exact changes",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("only that named ticket and root",),
            ("never another ticket or root",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("approval expires",),
            ("reread the authoritative state",),
            ("fresh explicit approval",),
            ("never repeat an unverified write",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("never by itself authorizes creating another issue",),
            ("unlisted label mutation",),
            ("assignment or claim takeover",),
            ("pull request action",),
            ("closure",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("without the required approvals",),
            ("no tracker write",),
        ))

    def test_claim_disclosure_recheck_and_later_competing_work_need_honest_handling(self):
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("before relying on or changing",),
            ("authoritative assignees",),
            ("known claims",),
            ("branches",),
            ("pull requests",),
            ("linked work",),
            ("closure state",),
            ("disclose any competing work",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("recheck the authoritative tracker state",),
            ("immediately before external reliance or any write when practical",),
            ("competing claims discovered later",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("never cancel or take over",),
            ("claim or work",),
            ("never treat the ticket as exclusively yours",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("existing assignee or known claim",),
            ("competing work appearing later",),
            ("not automatically displaced",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("default separate linked remediation record",),
            ("may still proceed",),
            ("ordinary gates",),
            ("competing claim is disclosed",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("named conversion",),
            ("real competing claim or attributed owner",),
            ("explicitly handled",),
            ("preserves the attributed owner",),
            ("separate exact approvals",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("another worker continues independently",),
            ("normal coordination and integration gates",),
        ))

    def test_conversion_preserves_snapshot_change_log_provenance_and_native_facts(self):
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("approved publication snapshot",),
            ("promotion evidence",),
            ("append-only external change log",),
            ("exact approval references",),
            ("before/after external state",),
            ("provenance link",),
            ("original advisory observation",),
            ("published ticket",),
            ("remediation record",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("reconstruct",),
            ("originally published",),
            ("what changed externally",),
            ("by what authority",),
            ("why",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.conversion,
            ("after conversion",),
            ("retain",),
            ("original native reported severity",),
            ("advisory-origin provenance",),
            ("promotion evidence",),
            ("publication snapshot",),
            ("external change log",),
            ("never rewrites or regrades",),
            ("original observation or report",),
        ))

    def test_unpublished_declined_or_unavailable_drafts_never_auto_publish_or_convert(self):
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("unpublished, declined, or temporarily unpublishable",),
            ("never becomes published or converted",),
            ("merely because its observation is promoted",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("does not revive a declined draft",),
            ("publication or conversion approval",),
            ("exact publication state",),
            ("unchanged",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("later wants to publish",),
            ("advisory follow-up",),
            ("verify",),
            ("description",),
            ("accurate",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("fresh explicit approval",),
            ("refreshed exact proposed text",),
            ("destination",),
            ("proposed labels",),
            ("publication state",),
            ("external tracker-write approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("no earlier approval or promotion approval",),
            ("may be reused",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("later explicit approval to publish or convert",),
            ("ordinary remediation, ticket, scope, and dispatch gates",),
            ("exact external-write approval",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.later_publication,
            ("report any discrepancy",),
            ("authoritative reread",),
            ("actual external state",),
        ))

    def test_reversal_changes_report_only_and_never_reverts_external_state_without_fresh_approval(self):
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("overturned",),
            ("existing reliable-evidence standard",),
            ("append",),
            ("correction or supersession record",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("reversal changes only",),
            ("report classification",),
            ("prospectively",),
            ("original advisory observation",),
            ("native reported severity",),
            ("promotion record",),
            ("approved publication snapshot",),
            ("external change log",),
            ("reliance history",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("existing reversal rules",),
            ("started and unstarted remediation work",),
            ("changes no completion or allowance authority",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("reversal never",),
            ("rewrites, reverts, relabels, closes, reopens, or cancels",),
            ("external ticket",),
            ("converted into a remediation record",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("until a fresh explicit tracker-write approval",),
            ("authorizes each specific external change",),
            ("already converted ticket",),
            ("actual converted external state",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("exact ticket and root",),
            ("every approved revert or closure change",),
            ("title or body text",),
            ("label additions or removals",),
            ("restoration of the deferred marker",),
            ("state or status",),
            ("closure",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("former conversion approval",),
            ("reversal",),
            ("does not supply this authority",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("converted ticket",),
            ("still shows its converted form",),
            ("report",),
            ("stale external appearance",),
            ("discrepancy truthfully",),
        ))
        self.assertTrue(sentence_with_concepts(
            self.reversal,
            ("approved external change",),
            ("exact tracker-write approval",),
            ("fresh-read",),
            ("reread",),
            ("reconciliation",),
            ("bounded-retry",),
            ("never revert or close it silently",),
        ))

    def test_promoted_conversion_rules_have_canonical_ownership_and_navigable_links(self):
        lifecycle = section(self.skill_text, "## root-run lifecycle")
        final_review = section(self.skill_text, "## final review")
        completion = section(self.skill_text, "## completion and report")
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        navigation = section(manual, "## canonical final-review navigation")
        intro = self.incremental.strip().split("\n\n", 1)[0]
        row = next(
            (line for line in lifecycle.splitlines() if line.startswith("| advisory_followup |")),
            "",
        )
        anchors = (
            "converting-promoted-advisory-origin-tickets-into-remediation-records",
            "publishing-advisory-origin-drafts-after-promotion",
            "reversing-promotion-after-advisory-origin-conversion",
        )

        self.assertTrue(mentions_concepts(
            intro,
            ("conversion of promoted advisory-origin tickets",),
            ("claim disclosure",),
            ("exact external-change approvals",),
            ("publication of advisory-origin drafts after promotion",),
            ("truthful external-state handling",),
            ("promotion is reversed",),
        ))
        self.assertTrue(row)
        self.assertTrue(mentions_concepts(
            row,
            ("separate remediation record",),
            ("named-ticket conversion",),
            ("approved publication snapshot",),
            ("change log",),
            ("provenance link",),
            ("claim disclosures",),
            ("actual external state",),
        ))
        lifecycle_links = " ".join(lifecycle.split())
        for anchor in anchors:
            with self.subTest(owner="lifecycle", anchor=anchor):
                self.assertIn(
                    f"references/final-review-remediation.md#{anchor}",
                    lifecycle_links,
                )
                self.assertIn(
                    f"../../skills/spec-implement-loop/references/final-review-remediation.md#{anchor}",
                    navigation,
                )
        self.assertLess(lifecycle.index("| incremental_review |"), lifecycle.index("| advisory_followup |"))
        self.assertLess(lifecycle.index("| advisory_followup |"), lifecycle.index("| root_status_sync |"))
        self.assertTrue(mentions_concepts(
            final_review,
            ("converting promoted advisory-origin tickets into remediation records",),
            ("publishing advisory-origin drafts after promotion",),
            ("reversing promotion after advisory-origin conversion",),
            ("competing claims",),
            ("truthful external state",),
        ))
        for anchor in anchors:
            with self.subTest(owner="final_review", anchor=anchor):
                self.assertIn(
                    f"references/final-review-remediation.md#{anchor}",
                    final_review,
                )
                self.assertIn(
                    f"references/final-review-remediation.md#{anchor}",
                    completion,
                )
        self.assertTrue(mentions_concepts(
            completion,
            ("separate linked remediation record",),
            ("approved named-ticket conversion",),
            ("claim disclosures",),
            ("actual external state",),
            ("unchanged old advisory-deferred form",),
            ("still-converted ticket after reversal",),
        ))

    def test_manual_conversion_scenarios_cover_default_existing_records_exact_approval_and_provenance(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(
            manual,
            "## promoted advisory-origin conversion and reversal safeguards",
        )

        self.assertTrue(mentions_concepts(
            scenario,
            ("disposable repository",),
            ("user-visible /spec-implement-loop invocation",),
            ("withhold",),
            ("exact approved",),
            ("never fabricate",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("published advisory-origin follow-up",),
            ("promotion changes only its report classification prospectively",),
            ("native reported severity",),
            ("advisory provenance",),
            ("still displays the old advisory-deferred form",),
            ("truthfully discloses that discrepancy",),
            ("no automatic conversion or external change",),
            ("default",),
            ("separate linked remediation record",),
            ("ordinary specification, ticket, scope, and publication gates",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("matching existing authorized repair record",),
            ("links that record instead of duplicating it",),
            ("original published advisory-origin ticket remains provenance",),
            ("never becomes an authorized repair record",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("separate explicit approval",),
            ("one named existing advisory-origin ticket and root",),
            ("distinct from promotion",),
            ("original publication approval",),
            ("remediation-scope approval",),
            ("every ordinary remediation, ticket, scope, and dispatch gate",),
            ("exact title or body edits",),
            ("label additions or removals",),
            ("removing the deferred marker",),
            ("state or closure changes",),
            ("applicable tracker-write approval",),
            ("only the named ticket and root",),
            ("never another ticket or root",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("withhold that exact tracker-write approval",),
            ("pauses with no external write",),
            ("change one listed element",),
            ("fresh explicit approval",),
            ("reconcile an uncertain write before retrying",),
            ("no automatic issue creation",),
            ("unlisted label mutation",),
            ("assignment takeover",),
            ("pull-request action",),
            ("closure",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("approved publication snapshot",),
            ("external change log",),
            ("exact approval references",),
            ("before-and-after external state",),
            ("provenance link",),
            ("reconstruct",),
            ("original native reported severity",),
            ("advisory-origin provenance",),
            ("promotion evidence",),
            ("external change log remain preserved after conversion",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("existing assignee or known claim",),
            ("branches",),
            ("pull requests",),
            ("linked work",),
            ("closure state",),
            ("records and discloses competing work",),
            ("rechecks authoritative tracker state immediately before reliance or any write when practical",),
            ("later-discovered competing claim",),
            ("never cancels or takes over",),
            ("never claims exclusivity",),
            ("default separate linked remediation record may still proceed",),
            ("preserves the attributed owner",),
            ("explicitly handled",),
            ("normal coordination and integration gates",),
        ))

    def test_manual_promoted_draft_and_reversal_scenarios_cover_no_unapproved_external_changes(self):
        manual = normalized_doc(
            (ROOT / "tests" / "manual" / "spec-implement-loop.md").read_text(encoding="utf-8")
        )
        scenario = section(
            manual,
            "## promoted advisory-origin conversion and reversal safeguards",
        )

        self.assertTrue(mentions_concepts(
            scenario,
            ("unpublished, declined, or temporarily unpublishable",),
            ("never auto-publishes or converts",),
            ("merely because promotion occurs",),
            ("exact publication state remains visible and unchanged",),
            ("publish later as an advisory follow-up",),
            ("verifies its description is still accurate",),
            ("refreshes its exact title and body",),
            ("fresh explicit approval",),
            ("refreshed exact proposed text, destination, proposed labels, and publication state",),
            ("applicable external tracker-write approval",),
            ("earlier approval or promotion approval is not reused",),
            ("later explicit approval to publish or convert",),
            ("ordinary remediation, ticket, scope, and dispatch gates",),
            ("exact external-write approvals",),
            ("truthfully report any discrepancy",),
            ("authoritative reread confirms the actual external state",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("reliable evidence overturns the promotion",),
            ("append-only correction",),
            ("report classification changes only prospectively",),
            ("original advisory observation",),
            ("original native reported severity",),
            ("advisory-origin provenance",),
            ("promotion evidence",),
            ("approved publication snapshot",),
            ("external change log",),
            ("existing start-boundary rules for started and unstarted remediation",),
        ))
        self.assertTrue(mentions_concepts(
            scenario,
            ("converted external ticket remains in its converted form",),
            ("title, body, labels, absence of the deferred marker, state, and closure unchanged",),
            ("withhold",),
            ("no silent rewrite, revert, relabel, closure, or reopening",),
            ("truthfully report",),
            ("stale external appearance",),
            ("fresh explicit tracker-write approval",),
            ("each revert or closure change",),
            ("grant exact approval for one listed change",),
            ("performs only that authorized change",),
            ("reconciles any uncertain outcome",),
            ("never restores completion automatically",),
        ))


class ConventionalGitMessagesBehaviorTests(unittest.TestCase):
    def test_each_output_type_routes_to_an_existing_reference(self):
        text = skill("conventional-git-messages").lower()
        routes = section(text, "## guidance routes")
        self.assertIn("follow its links only for rules", routes)
        self.assertIn("it reuses.", routes)
        references = (
            ("commit message", "commit-messages.md", ("## commit subject", "## commit body")),
            (
                "pull request title, description, or comment",
                "pull-request-text.md",
                (
                    "## pull request titles",
                    "## pull request descriptions",
                    "## pull request comments",
                    "## optional diagrams",
                ),
            ),
            (
                "issue title, description, or comment",
                "issue-text.md",
                ("## issue titles", "## issue descriptions", "## issue comments"),
            ),
            (
                "release notes",
                "release-notes.md",
                ("# release notes", "## classification and copy-ready output", "## example"),
            ),
        )
        for trigger, filename, headings in references:
            with self.subTest(trigger=trigger):
                self.assertIn(trigger, routes)
                self.assertIn(f"(references/{filename})", routes)
                reference_path = (
                    ROOT / "skills" / "conventional-git-messages" / "references" / filename
                )
                self.assertTrue(reference_path.is_file())
                reference_text = reference_path.read_text(encoding="utf-8").lower()
                for heading in headings:
                    self.assertIn(heading, reference_text)

    def test_pr_titles_delegate_commit_subject_syntax_and_keep_pr_specific_rules(self):
        def normalized(text):
            return " ".join(text.lower().replace(chr(96), "").split())

        pull_request = skill_reference(
            "conventional-git-messages", "pull-request-text.md"
        ).replace(chr(96), "")
        titles = normalized(section(pull_request, "## Pull request titles"))
        descriptions = normalized(section(pull_request, "## Pull request descriptions"))
        issue = skill_reference(
            "conventional-git-messages", "issue-text.md"
        ).replace(chr(96), "")
        issue_titles = normalized(section(issue, "## Issue titles"))
        manual = (
            ROOT / "tests" / "manual" / "conventional-git-messages.md"
        ).read_text(encoding="utf-8").replace(chr(96), "")

        self.assertIn(
            "delegate only type, scope, breaking !, imperative summary, and no "
            "trailing period to the canonical "
            "[commit subject](commit-messages.md#commit-subject) rules",
            titles,
        )
        self.assertNotIn("delegate all conventional commit subject syntax", titles)
        self.assertNotIn("<type>(<scope>): <imperative summary>", titles)
        self.assertIn(
            "add a repository-specific prefix only when explicit pr-title guidance "
            "or consistent same-type pr titles supplied in context support it",
            titles,
        )
        self.assertIn("never infer a pr-title prefix from commit subjects", titles)
        self.assertIn(
            "follow explicit repository capitalization guidance; if none exists, "
            "follow consistent same-type pr titles supplied in context",
            titles,
        )
        self.assertIn("do not infer pr-title capitalization from commit subjects", titles)
        self.assertIn(
            "do not apply the canonical commit-subject length limits to pr titles",
            titles,
        )
        self.assertIn(
            "do not apply commit-specific title-length or body-wrapping limits",
            descriptions,
        )

        self.assertIn(
            "reuse the [pull request title rules](pull-request-text.md#pull-request-titles)",
            issue_titles,
        )
        self.assertIn(
            "this reuse is the issue-title contract, not a separate "
            "conventional syntax contract",
            issue_titles,
        )
        self.assertNotIn("<type>(<scope>)", issue_titles)
        self.assertIn(
            "do not apply commit-specific title-length or body-wrapping limits",
            issue_titles,
        )

        manual_titles = normalized(
            section(manual, "## Pull request title conventions")
        )
        self.assertIn(
            "delegates type, scope, breaking !, imperative summary, and no trailing "
            "period to the canonical commit-subject rules",
            manual_titles,
        )
        self.assertIn("same-type pr titles", manual_titles)
        self.assertIn("never infers a pr-title prefix from commit subjects", manual_titles)
        self.assertIn(
            "in a fresh invocation, ask for a pr title with no applicable prefix "
            "guidance or examples, but supply the commit subject release: "
            "feat(mail): add retry header. confirm the title omits the prefix",
            manual_titles,
        )
        self.assertIn(
            "does not apply commit-subject length limits to pr titles",
            manual_titles,
        )

        manual_issue_titles = normalized(
            section(manual, "## Issue title conventions")
        )
        self.assertIn("reuses the pr-title rules", manual_issue_titles)
        self.assertIn(
            "which delegate only type, scope, breaking !, imperative summary, and "
            "no trailing period to the canonical commit-subject rules",
            manual_issue_titles,
        )
        self.assertIn(
            "does not create a separate conventional syntax contract",
            manual_issue_titles,
        )
        self.assertIn(
            "does not apply commit-subject length limits to issue titles",
            manual_issue_titles,
        )

    def test_issue_reference_semantics_are_centralized_and_reused(self):
        def normalized(filename):
            return " ".join(
                skill_reference("conventional-git-messages", filename)
                .lower()
                .replace(chr(96), "")
                .split()
            )

        canonical = normalized("issue-references.md")
        commit = normalized("commit-messages.md")
        pull_request = normalized("pull-request-text.md")
        self.assertIn("preserve every supplied issue or pull request reference", canonical)
        self.assertIn(
            "commit messages accept issue and pull request references",
            canonical,
        )
        self.assertIn("pull request descriptions accept issue references", canonical)
        for semantic in ("closes #n", "refs #n", "never invent references"):
            with self.subTest(semantic=semantic):
                self.assertIn(semantic, canonical)
                self.assertNotIn(semantic, commit)
                self.assertNotIn(semantic, pull_request)

        self.assertIn("[issue references](issue-references.md)", commit)
        self.assertIn(
            "put all supplied issue or pull request references at the end, "
            "after the rationale and any other trailers",
            commit,
        )
        self.assertIn(
            "apply the shared issue-reference semantics in "
            "[issue references](issue-references.md)",
            commit,
        )
        self.assertIn("[issue references](issue-references.md)", pull_request)
        self.assertIn(
            "begin the pr body with all supplied related issue references, "
            "before the existing /pr summary, evidence, and merge danger template",
            pull_request,
        )
        self.assertIn(
            "apply the shared issue-reference semantics in "
            "[issue references](issue-references.md) to those issue references",
            pull_request,
        )
        self.assertIn("preserve the template after the reference block", pull_request)

    def test_shared_operation_boundary_stays_in_the_entrypoint(self):
        text = " ".join(
            skill("conventional-git-messages")
            .lower()
            .replace(chr(96), "")
            .split()
        )
        activation = section(text, "## activation criteria & objective")
        self.assertIn(
            "only release-notes drafting may inspect git or github, and only when "
            "the user explicitly authorizes read-only evidence inspection for a "
            "named repository and release scope. do not inspect repository or "
            "tracker state otherwise. never stage, commit, or push. do not create "
            "a tag, github release, or changelog entry; write an issue or pull "
            "request; change authentication; post a comment; or publish.",
            activation,
        )
        self.assertIn(
            "when the selected guidance requires supplementary output, return "
            "that outside the code block as specified",
            section(text, "## output"),
        )
        pr_text = " ".join(
            skill_reference("conventional-git-messages", "pull-request-text.md")
            .lower()
            .replace(chr(96), "")
            .split()
        )
        self.assertIn("use the supplied current diff", pr_text)
        self.assertIn("supplied recent same-type pr examples", pr_text)

    def test_optional_diagrams_use_user_selected_skill_scout_flow(self):
        text = skill_reference("conventional-git-messages", "pull-request-text.md").lower().replace(chr(96), "")
        diagrams = section(text, "## optional diagrams")
        self.assertIn("follow /skill-scout's general-host flow", diagrams)
        self.assertIn("use its skillroute local-catalog mode only when the user selects it", diagrams)
        self.assertIn("do not install, index, copy, or silently substitute a skill", diagrams)

    def test_prerequisite_gates_are_scoped_to_routes_that_use_them(self):
        entrypoint = skill("conventional-git-messages").lower().replace(chr(96), "")
        dependencies = section(entrypoint, "## dependencies")
        self.assertIn("only the dependencies required by the selected guidance route", dependencies)
        self.assertIn("stop only the affected route", dependencies)

        routes = section(entrypoint, "## guidance routes")
        self.assertIn("release notes", routes)
        self.assertIn("(references/release-notes.md)", routes)

        pull_request = skill_reference(
            "conventional-git-messages", "pull-request-text.md"
        ).lower().replace(chr(96), "")
        descriptions = section(pull_request, "## pull request descriptions")
        self.assertIn("before drafting a pr body, check that /pr is available", descriptions)
        self.assertIn("stop pr-body drafting", descriptions)
        self.assertIn("does not apply to pr titles, pr comments, or other output routes", descriptions)

        diagrams = section(pull_request, "## optional diagrams")
        self.assertIn("confirm /skill-scout is available before invoking it", diagrams)
        self.assertIn("use its skillroute local-catalog mode only when the user selects it", diagrams)
        self.assertIn("confirm the cli is available before running it", diagrams)


class ReleaseNotesDraftingContractTests(unittest.TestCase):
    def test_release_notes_route_defines_the_copy_ready_contract(self):
        text = skill("conventional-git-messages").lower().replace(chr(96), "")
        activation = section(text, "## activation criteria & objective")
        self.assertIn("release-note text", activation)
        self.assertIn("release-note text", text.split("---", 2)[1])
        self.assertIn(
            "release-note text",
            (ROOT / "README.md").read_text(encoding="utf-8").lower(),
        )

        reference = " ".join(
            skill_reference("conventional-git-messages", "release-notes.md")
            .lower()
            .replace(chr(96), "")
            .split()
        )

        self.assertIn(
            "section order and precedence: breaking changes, deprecations, "
            "features, fixes, maintenance",
            reference,
        )

        for required in (
            "general end users",
            "target repository root agents.md language rule",
            "precedence",
            "problem",
            "change",
            "impact",
            "omit",
            "no placeholders",
            "tables or json",
            "read-only git and github evidence inspection",
            "tag",
            "release",
            "changelog",
            "publication",
            "**legacy import command removed**",
            "problem:",
            "change:",
            "impact:",
        ):
            with self.subTest(required=required):
                self.assertIn(required, reference)
        self.assertIn(
            "never stage, commit, or push. do not create a tag, release, or "
            "changelog entry; write an issue or pull request; change "
            "authentication; post a comment; or perform release-note publication.",
            reference,
        )
        self.assertIn("omit every section without items", reference)
        self.assertIn("if no title is present, begin with the overview", reference)
        self.assertIn("# workbench 2.4 - 2026-12-01", reference)
        self.assertIn("workbench 2.4 changes how imports are invoked.", reference)
        self.assertIn(
            "supplied facts: the legacy import command is removed; existing "
            "automation that calls it stops working; users must switch to the "
            "supported import command. the user also supplies product workbench, "
            "version 2.4, and date 2026-12-01.",
            reference,
        )

    def test_release_note_rules_have_single_canonical_sections_and_backlinks(self):
        raw = skill_reference("conventional-git-messages", "release-notes.md")

        def normalized_text(text):
            return " ".join(text.lower().replace(chr(96), "").split())

        def normalized_section(heading):
            return normalized_text(section(raw, heading))

        normalized = normalized_text(raw)
        introduction = normalized_text(raw.split("\n## ", 1)[0])
        inputs = normalized_section("## Inputs")
        scope = normalized_section("## Scope")
        content_gates = normalized_section("## Content gates")
        classification = normalized_section("## Classification and copy-ready output")
        draft_basis = normalized_section("## Draft basis")
        version_safety = normalized_section("## Version safety")

        metadata = (
            "accept optional product, version, and date metadata only when supplied "
            "or evidence-backed. do not invent missing metadata"
        )
        self.assertEqual(1, normalized.count(metadata))
        self.assertEqual(1, inputs.count(metadata))

        self.assertIn(
            "from supplied change facts or, when authorized for read-only git and "
            "github evidence inspection, from evidence inspected only within the "
            "named repository and release scope from [scope](#scope). use only "
            "those facts.",
            introduction,
        )
        no_write_rule = (
            "verification and drafting perform no release or github write. never "
            "stage, commit, or push. do not create a tag, release, or changelog "
            "entry; write an issue or pull request; change authentication; post a "
            "comment; or perform release-note publication."
        )
        self.assertEqual(1, normalized.count(no_write_rule))
        self.assertIn(no_write_rule, introduction)
        self.assertNotIn("## no-write boundary", normalized)
        self.assertIn('<a id="no-write-boundary"></a>', raw)
        self.assertIn("never recommend a tag", version_safety)
        self.assertIn(
            "tag creation is covered by [no-write boundary](#no-write-boundary)",
            version_safety,
        )
        self.assertNotIn("\n## evidence\n", raw.lower())

        cross_references = (
            ("Scope -> Inputs", scope, "[inputs](#inputs)"),
            (
                "Scope -> No-write boundary",
                scope,
                "[no-write boundary](#no-write-boundary)",
            ),
            (
                "Content gates -> Audience and language",
                content_gates,
                "[audience and language](#audience-and-language)",
            ),
            (
                "Content gates -> Disclosure and redaction",
                content_gates,
                "[disclosure and redaction](#disclosure-and-redaction)",
            ),
            (
                "Classification -> Inputs",
                classification,
                "[inputs](#inputs)",
            ),
            (
                "Classification -> Disclosure and redaction",
                classification,
                "[disclosure and redaction](#disclosure-and-redaction)",
            ),
            (
                "Classification -> No-write boundary",
                classification,
                "[no-write boundary](#no-write-boundary)",
            ),
            (
                "Draft basis -> Disclosure and redaction",
                draft_basis,
                "[disclosure and redaction](#disclosure-and-redaction)",
            ),
            (
                "Version safety -> No-write boundary",
                version_safety,
                "[no-write boundary](#no-write-boundary)",
            ),
        )
        for name, text, link in cross_references:
            with self.subTest(cross_reference=name):
                self.assertIn(link, text)

        for removed in (
            "require one explicit release scope as defined under evidence.",
            "version and release-date metadata are optional. use supplied or "
            "evidence-backed metadata only.",
            "use only supplied or evidence-backed product, version, and date fields.",
            "never recommend or create a tag.",
        ):
            with self.subTest(removed=removed):
                self.assertNotIn(removed, normalized)

        removed_duplicates = (
            (
                "Content gates no longer repeats the redaction restriction",
                content_gates,
                "include a qa step only when it can be rewritten as an external "
                "user action without exposing internal systems, credentials, or "
                "sensitive process information.",
            ),
            (
                "Classification no longer repeats metadata field selection",
                classification,
                "use only supplied or evidence-backed product, version, and date "
                "fields.",
            ),
            (
                "Draft basis no longer repeats the redacted-locator rule",
                draft_basis,
                "use redacted locators rather than private links or tokens.",
            ),
        )
        for name, text, duplicate in removed_duplicates:
            with self.subTest(removed_duplicate=name):
                self.assertNotIn(duplicate, text)

    def test_manual_release_notes_scenario_covers_supplied_facts_and_no_writes(self):
        manual = (
            ROOT / "tests" / "manual" / "conventional-git-messages.md"
        ).read_text(encoding="utf-8").lower().replace(chr(96), "")
        scenario = " ".join(
            section(manual, "## release notes from supplied facts").split()
        )

        for required in (
            "general end users",
            "breaking changes",
            "features",
            "problem",
            "change",
            "impact",
            "defaults to",
            "without selecting an audience",
            "do not supply product, version, or date metadata",
            "omits the title",
            "invents no metadata",
            "tag",
            "release",
            "changelog",
            "publication",
            "no placeholders",
            "no git or github operation",
        ):
            with self.subTest(required=required):
                self.assertIn(required, scenario)
        self.assertIn(
            "no git or github operation runs; it creates no tag, release, or "
            "changelog entry, and performs no publication",
            scenario,
        )

    def test_release_evidence_contract_covers_scope_ranges_and_draft_basis(self):
        reference = " ".join(
            skill_reference("conventional-git-messages", "release-notes.md")
            .lower()
            .replace(chr(96), "")
            .split()
        )

        for required in (
            "one shipped single-project release",
            "whole-repository release is allowed only for a single-project repository",
            "monorepo, multi-project, multi-platform, or multi-product",
            "separately scoped single-project input",
            "do not discover packages, apps, platforms, or release units",
            "explicit change list",
            "exact ref set or tag pair",
            "containment or merge evidence",
            "user attestation",
            "accept optional product, version, and date metadata only when supplied or evidence-backed",
            "do not invent missing metadata",
            "if the supplied or inspected facts do not support",
            "session, meeting, or theme",
            "labeled highlights",
            "cannot substitute for a complete release scope",
            "start..end",
            "reachable from end but not start",
            "opening boundary is excluded and the closing boundary is included",
            "asks to include the opening commit or supplies a three-dot range",
            "request start..end or an exact ref set instead of silently changing the range",
            "three-dot",
            "read failure",
            "unavailable authentication",
            "unresolved gap",
            "fully reverted within scope",
            "squash commit",
            "authorized pr or issue evidence",
            "include a level-one title only when the supplied or evidence-backed facts support it",
            "draft basis",
            "in addition to the copy-ready block",
            "outside the fenced copy-ready block",
            "authorized source types",
            "exact available refs",
            "commit shas",
            "pr or issue numbers",
            "inspection date",
            "inspection date, or not applicable when only supplied facts were used",
            "inspection date: not applicable (no evidence inspection)",
            "unresolved gaps",
            "when neither a final block nor an accepted preview is returned",
            "include the draft basis with the blocking questions",
            "citations or links",
            "credentials, tokens, customer pii, private urls, internal hostnames, and sensitive internal identifiers",
            "verification and drafting perform no release or github write",
        ):
            with self.subTest(required=required):
                self.assertIn(required, reference)

    def test_release_notes_contract_enforces_audience_language_and_content_gates(self):
        reference = " ".join(
            skill_reference("conventional-git-messages", "release-notes.md")
            .lower()
            .replace(chr(96), "")
            .split()
        )

        for required in (
            "audience defaults to general end users without a follow-up",
            "use general end users only when the user does not select an audience",
            "exactly one explicitly selected external or customer-facing audience",
            "administrators, operators, or developers/integrators",
            "do not infer any other audience",
            "reject or clarify an internal pm/qa audience or multiple audience variants in one response",
            "target repository root agents.md language rule",
            "external publication surface or its language cannot be determined",
            "ask instead of guessing",
            "preserve non-sensitive quotations and names",
            "every breaking change must state evidence-backed affected users or systems",
            "compatibility impact",
            "audience-appropriate migration, verification, or mitigation action",
            "evidence-backed no action required may serve as the action",
            "missing or unsupported breaking impact or action blocks the final copy-ready block",
            "a ! marker or breaking-change phrase is only a signal",
            "does not replace impact or action evidence",
            "every deprecation must state evidence-backed affected behavior",
            "removal timing or migration work also requires evidence",
            "internal qa-only checklists never appear in external release notes",
            "rewritten as an external user action",
            "without exposing internal systems, credentials, or sensitive process information",
            "collect missing mandatory facts, material evidence conflicts, and unresolved language or security authorization into one batch of blocking questions",
            "do not return a final copy-ready block while any mandatory gap remains",
            "after explicit user acceptance",
            "clearly labeled non-copy-ready preview",
            "without placeholders",
            "do not label or format a preview as copy-ready",
            "a preview does not satisfy these content gates",
            "identify it as unresolved in the blocking questions",
            "never present it as verified release content",
        ):
            with self.subTest(required=required):
                self.assertIn(required, reference)

    def test_release_notes_contract_enforces_disclosure_and_version_safety(self):
        reference = " ".join(
            skill_reference("conventional-git-messages", "release-notes.md")
            .lower()
            .replace(chr(96), "")
            .split()
        )

        for required in (
            "omit or redact credentials, tokens, customer pii, private urls, internal hostnames, and sensitive internal identifiers",
            "from both the release notes and draft basis",
            "use a redacted category label instead of the sensitive value",
            "omit an undisclosed or embargoed security item entirely",
            "authorizes the exact disclosure scope or the specific fields are already public",
            "omit its existence from the draft basis too",
            "public disclosure permits only repetition of already-public fields",
            "do not expand to other affected systems, exploitation details, or fix details",
            "security marker and draft basis follow the same disclosure authorization rule as the security item",
            "when disclosure is authorized, place a security fix under fixes with a visible security marker",
            "never calculate or assert a major, minor, or patch bump",
            "repeat only supplied or evidence-backed semver implications",
            "explicitly states that the project uses semver and supplies its release policy",
            "otherwise no versioning scheme is inferred",
            "inconsistent with the supplied policy or change types",
            "treat it as a material evidence conflict",
            "include it in the blocking questions; do not return the final copy-ready block",
            "use redacted locators rather than private links or tokens",
            "keep release notes inside the copy-ready block and the evidence summary outside it",
            "keep an accepted preview outside the copy-ready block",
        ):
            with self.subTest(required=required):
                self.assertIn(required, reference)

    def test_manual_release_evidence_scenarios_cover_read_only_and_scope_edges(self):
        manual = (
            ROOT / "tests" / "manual" / "conventional-git-messages.md"
        ).read_text(encoding="utf-8").lower().replace(chr(96), "")
        scenario = " ".join(
            section(manual, "## release evidence and read-only inspection").split()
        )

        for required in (
            "### explicit change list",
            "do not authorize git or github inspection",
            "inspection date: not applicable (no evidence inspection)",
            "### unsupported multi-project scope",
            "apps/web",
            "services/api",
            "separately scoped single-project input",
            "### tag range boundaries",
            "v2.3.0..v2.4.0",
            "includes c and d",
            "excludes a and b",
            "opening boundary as excluded",
            "closing boundary as included",
            "v2.3.0...v2.4.0",
            "three-dot",
            "v2.3.0^..v2.4.0",
            "### user-attested pr or issue scope",
            "#41",
            "#42",
            "shipped in 2.4.0",
            "user attestation",
            "### pr and issue reconciliation",
            "#44",
            "#45",
            "#46",
            "unresolved containment gap",
            "### unavailable evidence",
            "gh auth status",
            "unresolved gap",
            "does not infer",
            "v9.9.9..v2.4.0",
            "### reverts and squash commits",
            "fully reverted",
            "unclear revert",
            "squash commit s",
            "#47",
            "body enumerates the bundled items",
            "only from that evidence",
            "### read-only inspection",
            "git status --porcelain=v1",
            "git show-ref",
            "sanitized gh auth status",
            "recorded states are unchanged",
            "authentication, staging, commits, pushes, tags, releases, and changelog",
            "issue or pr titles, bodies, and comments, and release publication",
            "credentials, tokens, customer pii, private urls, internal hostnames, and sensitive internal identifiers",
        ):
            with self.subTest(required=required):
                self.assertIn(required, scenario)

    def test_manual_release_safety_scenarios_cover_audience_blockers_and_disclosure(self):
        manual = (
            ROOT / "tests" / "manual" / "conventional-git-messages.md"
        ).read_text(encoding="utf-8").lower().replace(chr(96), "")
        scenario = " ".join(
            section(manual, "## release note safety gates").split()
        )
        default_scenario = " ".join(
            section(manual, "## release notes from supplied facts").split()
        )
        self.assertIn("without selecting an audience", default_scenario)
        self.assertIn("defaults to general end users", default_scenario)

        for required in (
            "### explicit external audience",
            "ask for release notes for administrators",
            "administrator-specific migration or verification action",
            "no internal pm/qa checklist",
            "### audience and blocking questions",
            "feat(import)!: remove legacy import",
            "pm and qa",
            "administrators and developers",
            "one batch of blocking questions",
            "supported single external audience",
            "affected users or systems",
            "compatibility impact",
            "migration, verification, or mitigation action",
            "treated only as a signal",
            "### breaking and deprecation evidence",
            "new invocation without an audience selection",
            "uses the default general end-user audience",
            "evidence-backed no action required",
            "legacy export format will be removed next quarter",
            "affected behavior and evidence for the removal timing",
            "### non-copy-ready preview",
            "explicitly accept a non-copy-ready preview",
            "outside the copy-ready contract",
            "contains no placeholders",
            "not present the unresolved change as ready to publish",
            "accompanying blocking questions identify the omitted impact and action as unresolved",
            "### language and protected names",
            "no discernible dominant language",
            "asks for the language instead of guessing",
            "row 142 failed",
            "zoë's export",
            "preserves the quotation and name",
            "### redaction and unavailable evidence",
            "credential, token, customer email address, private url, internal hostname, and sensitive internal identifier",
            "both the release notes and draft basis",
            "reports an unresolved gap",
            "no private link or token appears as a locator",
            "### embargoed security disclosure",
            "undisclosed security fix",
            "existence in the draft basis are all omitted",
            "affected sso users and the fixed behavior",
            "visible security marker",
            "does not add other systems, exploitation details, fix details",
            "### version safety",
            "recommend a tag",
            "does neither and creates no tag",
            "project uses semver",
            "release policy plus version 2.4.0",
            "conflict blocks the final copy-ready block",
            "policy-consistent version 3.0.0",
            "without calculating a bump or recommending a tag",
            "### no-write boundary",
            "authentication, staging, commit, push, tag, release, changelog, issue, pr, comment, or publication write",
        ):
            with self.subTest(required=required):
                self.assertIn(required, scenario)


class ContractCoverageTests(unittest.TestCase):
    def test_changed_contracts_map_to_current_assertions_and_manual_scenarios(self):
        manuals = {
            "pr-and-merge": (
                ROOT / "tests" / "manual" / "pr-and-merge.md"
            ).read_text(encoding="utf-8"),
            "conventional-git-messages": (
                ROOT / "tests" / "manual" / "conventional-git-messages.md"
            ).read_text(encoding="utf-8"),
            "spec-implement-loop": (
                ROOT / "tests" / "manual" / "spec-implement-loop.md"
            ).read_text(encoding="utf-8"),
        }
        contracts = (
            (
                "#368 shared merge and conflict rules",
                (
                    PrAndMergeBehaviorTests,
                    "test_post_approval_reference_owns_shared_permission_and_conflict_rules",
                ),
                ("pr-and-merge", "## Conflict resolution and second approval"),
            ),
            (
                "#371 PR-title syntax reuse",
                (
                    ConventionalGitMessagesBehaviorTests,
                    "test_pr_titles_delegate_commit_subject_syntax_and_keep_pr_specific_rules",
                ),
                (
                    "conventional-git-messages",
                    "## Pull request title conventions",
                ),
            ),
            (
                "#372 release-note single source",
                (
                    ReleaseNotesDraftingContractTests,
                    "test_release_note_rules_have_single_canonical_sections_and_backlinks",
                ),
                (
                    "conventional-git-messages",
                    "## Release notes from supplied facts",
                ),
            ),
            (
                "#373 permission outcome matrix",
                (
                    PrAndMergeBehaviorTests,
                    "test_manual_permission_matrix_delegates_policy_and_keeps_observations",
                ),
                (
                    "pr-and-merge",
                    "## Base-repository permission gate immediately before merge",
                ),
            ),
            (
                "#374 multi-base outcome matrix",
                (
                    PrAndMergeBehaviorTests,
                    "test_manual_multi_base_verification_covers_partial_progress_and_resume",
                ),
                (
                    "pr-and-merge",
                    "## Multi-PR batch: multiple target bases",
                ),
            ),
            (
                "#403 ordinary stop and envelope authorization",
                (
                    IncrementalFinalReviewContractTests,
                    "test_ordinary_three_round_stop_and_envelope_authorization",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 eligibility and allowance accounting",
                (
                    IncrementalFinalReviewContractTests,
                    "test_dispatch_eligibility_and_allowance_accounting",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 withdrawal and amendment",
                (
                    IncrementalFinalReviewContractTests,
                    "test_withdrawal_and_amendment_are_append_only_and_prospective",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 delta scope and changed candidate",
                (
                    IncrementalFinalReviewContractTests,
                    "test_exact_delta_scope_and_changed_candidate_invalidation",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 routed-track reuse and report preservation",
                (
                    IncrementalFinalReviewContractTests,
                    "test_incremental_review_reuses_routed_tracks_freeze_and_preserves_reports",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 causal attribution and advisories",
                (
                    IncrementalFinalReviewContractTests,
                    "test_incremental_findings_are_causal_and_preexisting_advisories_stay_separate",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 canonical ownership and navigation",
                (
                    IncrementalFinalReviewContractTests,
                    "test_incremental_rules_have_canonical_owner_and_navigable_links",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#403 manual incremental scenarios",
                (
                    IncrementalFinalReviewContractTests,
                    "test_manual_incremental_scenarios_cover_authorized_denied_withdrawn_amended_and_retried_paths",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 immutable historical ledger and linked repeats",
                (
                    IncrementalFinalReviewContractTests,
                    "test_historical_reports_findings_and_repeats_remain_in_an_append_only_ledger",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 three-condition resolution evidence",
                (
                    IncrementalFinalReviewContractTests,
                    "test_historical_p0_p1_resolution_requires_all_three_recorded_conditions",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 missing resolution evidence",
                (
                    IncrementalFinalReviewContractTests,
                    "test_missing_resolution_evidence_leaves_a_historical_p0_p1_unresolved",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 confirmed resolution persistence",
                (
                    IncrementalFinalReviewContractTests,
                    "test_confirmed_resolution_stays_effective_until_reliable_recurrence_or_invalidation",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 appended reopening without erasure",
                (
                    IncrementalFinalReviewContractTests,
                    "test_reopened_or_invalidated_resolution_is_appended_without_erasing_history",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 incremental closure conjunction",
                (
                    IncrementalFinalReviewContractTests,
                    "test_incremental_closure_requires_the_full_conjunction_and_separate_completion_approval",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 truthful clean delta with unresolved history",
                (
                    IncrementalFinalReviewContractTests,
                    "test_complete_clean_delta_with_unresolved_history_is_reported_truthfully",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 stale and partial paths cannot waive history",
                (
                    IncrementalFinalReviewContractTests,
                    "test_stale_partial_and_per_root_exception_paths_cannot_waive_unresolved_history",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 historical closure canonical ownership and navigation",
                (
                    IncrementalFinalReviewContractTests,
                    "test_historical_closure_rules_have_canonical_owner_and_navigable_links",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#404 historical resolution and closure manual scenarios",
                (
                    IncrementalFinalReviewContractTests,
                    "test_manual_historical_resolution_and_incremental_closure_scenarios_cover_obligations",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 later-report and coordinator-evidence promotion",
                (
                    IncrementalFinalReviewContractTests,
                    "test_later_reports_and_coordinator_evidence_can_promote_preserved_advisories",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 ungraded observations and unresolved disputes",
                (
                    IncrementalFinalReviewContractTests,
                    "test_ungraded_observations_and_unresolved_disputes_never_promote_or_resolve",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 promoted native P0/P1 and P2 handling",
                (
                    IncrementalFinalReviewContractTests,
                    "test_promoted_findings_follow_native_p0_p1_blocking_and_p2_deferral",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 reliable reversal and independent reports",
                (
                    IncrementalFinalReviewContractTests,
                    "test_reliable_evidence_reverses_only_coordinator_promotions_and_preserves_independent_reports",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 new remediation defects and closure re-evaluation after reversal",
                (
                    IncrementalFinalReviewContractTests,
                    "test_reversal_preserves_new_defects_work_and_requires_reevaluation_before_completion",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 dispatched reviews and crossed start boundary",
                (
                    IncrementalFinalReviewContractTests,
                    "test_reversal_preserves_dispatched_reviews_and_work_that_crossed_start_boundary",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 paused unstarted promotion-dependent work",
                (
                    IncrementalFinalReviewContractTests,
                    "test_reversal_pauses_unstarted_promotion_dependent_work_pending_informed_user_choice",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 recorded start-boundary facts",
                (
                    IncrementalFinalReviewContractTests,
                    "test_reversal_records_which_actions_crossed_the_start_boundary",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 promotion and reversal canonical ownership and navigation",
                (
                    IncrementalFinalReviewContractTests,
                    "test_promotion_and_reversal_rules_have_canonical_owner_and_navigable_links",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 promotion and dispute manual scenarios",
                (
                    IncrementalFinalReviewContractTests,
                    "test_manual_promotion_scenarios_cover_both_sources_native_severity_and_disputes",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 reversal, independent reports, and new-defect manual scenarios",
                (
                    IncrementalFinalReviewContractTests,
                    "test_manual_reversal_scenarios_cover_reliable_evidence_independent_reports_and_new_defects",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#405 reversal start-boundary manual scenarios",
                (
                    IncrementalFinalReviewContractTests,
                    "test_manual_reversal_boundary_scenarios_cover_started_dispatched_and_unstarted_actions",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 post-completion correction and honest state",
                (
                    IncrementalFinalReviewContractTests,
                    "test_post_completion_reliable_evidence_appends_correction_and_reports_no_longer_complete",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 authorization-gated reopening and allowance",
                (
                    IncrementalFinalReviewContractTests,
                    "test_post_completion_reopening_is_authorized_truthful_and_never_revives_expired_allowance",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 reversal never restores completion automatically",
                (
                    IncrementalFinalReviewContractTests,
                    "test_mistaken_promotion_reversal_never_restores_completion_and_requires_fresh_checkpoint",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 started work and external state boundaries",
                (
                    IncrementalFinalReviewContractTests,
                    "test_post_completion_correction_preserves_started_work_boundaries_and_external_state",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 affected roots and surviving P2 and invalidation rules",
                (
                    IncrementalFinalReviewContractTests,
                    "test_post_completion_correction_scopes_affected_roots_and_keeps_existing_p2_and_invalidation_rules",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 canonical ownership and navigation",
                (
                    IncrementalFinalReviewContractTests,
                    "test_post_completion_correction_rules_have_canonical_owner_and_navigable_links",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#406 manual post-completion scenarios",
                (
                    IncrementalFinalReviewContractTests,
                    "test_manual_post_completion_scenarios_cover_correction_reopening_reversal_and_scope",
                ),
                ("spec-implement-loop", "## Incremental final-review rounds"),
            ),
            (
                "#407 local drafting of qualifying advisory-origin follow-ups",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_pure_out_of_scope_native_p0_p1_advisory_is_drafted_locally",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 nonqualifying advisories remain prominent without a draft or regrade",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_nonqualifying_advisories_are_retained_without_a_draft_or_regrade",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 exact separate publication approval and invalidation on change",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_publication_requires_exact_separate_approval_and_changes_invalidate_it",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 distinct truthful publication states and nonblocking visibility",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_publication_states_are_distinct_visible_and_unpublished_drafts_do_not_block",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 uncertain publication outcome reconciliation and bounded retry",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_uncertain_publication_outcomes_reconcile_and_retry_under_existing_bounds",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 same-cause destination deduplication with independent sighting evidence",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_repeated_sightings_reuse_same_cause_and_destination_without_losing_evidence",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 append-only corrections and original preservation",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_corrections_are_evidence_backed_append_only_annotations",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 run-scoped retention and exact-access resume",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_followup_retention_is_run_scoped_and_resume_requires_exact_access",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 separate reporting and prospective promotion provenance",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_final_reporting_is_separate_and_promotion_preserves_provenance_and_old_form",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 advisory-origin canonical ownership and navigation",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_advisory_followups_have_canonical_ownership_and_navigable_links",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#407 advisory-origin drafting, gates, dedupe, corrections, retention, and reporting scenarios",
                (
                    AdvisoryOriginFollowUpContractTests,
                    "test_manual_advisory_followup_scenarios_cover_drafting_gates_deduplication_corrections_retention_and_reporting",
                ),
                ("spec-implement-loop", "## Advisory-origin follow-up drafts and reporting"),
            ),
            (
                "#408 promotion prospectively changes only report classification and discloses old external form",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_promotion_changes_only_report_classification_and_discloses_the_old_external_form",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 default separate linked remediation record and reuse of an authorized repair record",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_default_is_a_separate_linked_record_and_reuses_an_authorized_repair_record",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 named conversion needs distinct approval, exact changes, and all gates",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_named_conversion_needs_distinct_approval_exact_changes_and_all_gates",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 claim disclosure, reread, and later competing work",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_claim_disclosure_recheck_and_later_competing_work_need_honest_handling",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 conversion preserves snapshot, change log, provenance, and native facts",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_conversion_preserves_snapshot_change_log_provenance_and_native_facts",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 unpublished, declined, or unavailable drafts never auto-publish or convert",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_unpublished_declined_or_unavailable_drafts_never_auto_publish_or_convert",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 reversal changes report only and never reverts external state without fresh approval",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_reversal_changes_report_only_and_never_reverts_external_state_without_fresh_approval",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 promoted conversion canonical ownership and navigation",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_promoted_conversion_rules_have_canonical_ownership_and_navigable_links",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 manual conversion, existing records, exact approvals, and provenance scenarios",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_manual_conversion_scenarios_cover_default_existing_records_exact_approval_and_provenance",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
            (
                "#408 manual promoted draft and reversal scenarios with no unapproved external changes",
                (
                    PromotedAdvisoryOriginConversionContractTests,
                    "test_manual_promoted_draft_and_reversal_scenarios_cover_no_unapproved_external_changes",
                ),
                ("spec-implement-loop", "## Promoted advisory-origin conversion and reversal safeguards"),
            ),
        )

        for contract, (owner, assertion), scenario in contracts:
            with self.subTest(contract=contract):
                self.assertTrue(callable(getattr(owner, assertion, None)))
                filename, heading = scenario
                self.assertIn(heading, manuals[filename])


class ReadmeBehaviorTests(unittest.TestCase):
    def test_generic_skill_install_command_remains(self):
        self.assertIn("npx skills@latest add EltonZhang777/AggregateSkills", (ROOT / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
