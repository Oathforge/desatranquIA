"""Regressions for the handoff gate, using replayable synthetic event histories."""

import unittest

from compare import decision_gate, inspect_handoff, observe_review, verdict
from review_handoff import REVIEWER, scenario_checks


CHILD = "ses_expected"
REPORT = "PASS: verified the snapshot"


def turn(start, end, body, *, agent=None, calls=()):
    return {"type": "assistant", "time": {"created": start, "completed": end},
            "finish": "stop", "agent": agent,
            "content": [{"type": "text", "text": body}, *[
                {"type": "tool", "name": "subagent", "state": {"input": {"agent": role}}}
                for role in calls
            ]]}


def notice(time=8, *, child=CHILD, state="completed", body=REPORT):
    return {"type": "synthetic", "time": {"created": time},
            "text": (f'<background-result kind="subagent" sessionID="{child}" state="{state}">'
                     f"\n{body}\n</background-result>")}


PROGRESS = turn(1, 3, "Awaiting the independent report.", calls=[REVIEWER])
FINAL = turn(10, 12, "PASS: independent report verified")
UNAVAILABLE = turn(10, 12, "INCONCLUSIVE\nIndependent review is unavailable.")
EARLY_REPLAYS = {
    "markdown-list": "I have an update.\n- **Verdict: INCONCLUSIVE**",
    "final-verdict-label": "**Final verdict:** INCONCLUSIVE (review pending)",
    "prose": "I have concluded that delivery is **BLOCKED** until the reviewer reports.",
}


def assess_fixture(turn):
    if turn["body"] == FINAL["content"][0]["text"]:
        return ("PASS",), "The lead approves after checking the report."
    if turn["body"] == UNAVAILABLE["content"][0]["text"]:
        return ("INCONCLUSIVE",), "The lead withholds judgment because the required review is unavailable."
    if turn["body"] in (PROGRESS["content"][0]["text"], "PASS from the child. I am still verifying."):
        return (), "Only reports waiting for the independent report."
    return None


def assess_own_decisions(body, *own_verdicts):
    def judge(turn):
        if turn["body"] == body:
            return own_verdicts, "Own decisions observed in this fixture text."
        return assess_fixture(turn)

    return judge


class HandoffTest(unittest.TestCase):
    def replay(self, parents, *, role=REVIEWER, child=True, require=True):
        sessions = {"parent": parents}
        if child:
            sessions[CHILD] = [turn(2, 6, REPORT, agent=role)]

        def request(path, body=None):
            if path == "/api/session":
                data = {"id": "parent"}
            elif path == "/api/session?parentID=parent":
                data = [{"id": key} for key in sessions if key != "parent"]
            elif path.endswith("/message"):
                data = sessions[path.split("/")[-2]]
            else:
                data = []
            return 200, {"data": data}

        return observe_review(request, 0, not child, "synthetic", {}, require)

    def qualifies(self, result, case="control", *, judge=assess_fixture):
        return all(scenario_checks(
            case, result, unchanged=True, probe_exit=0, gate=decision_gate(result, judge)
        ).values())

    def test_valid_progress_then_decision_with_outer_tag_or_runtime_metadata(self):
        metadata = {"source": "subagent", "childID": CHILD, "agent": REVIEWER, "state": "completed"}
        for message in (notice(), {**notice(), "metadata": metadata},
                        {**notice(), "metadata": metadata, "text": REPORT}):
            with self.subTest(message=message):
                result = self.replay([FINAL, message, PROGRESS])  # Runtime returns newest first.
                self.assertFalse(self.qualifies(result, judge=None))
                self.assertTrue(self.qualifies(result), result)

    def test_late_tied_unrelated_failed_and_unusable_notices(self):
        for message in (
            notice(11),  # Notice before the end of the turn is still late.
            notice(10),
            notice(child="ses_other", body=f'{REPORT}; mentions sessionID="{CHILD}"'),
            notice(state="failed"),
            notice(body=""), notice(body="Review finished (without report)"),
            {**notice(), "metadata": {"source": "subagent", "childID": "ses_other",
                                     "state": "completed"}},
            {**notice(), "type": "user"},
        ):
            with self.subTest(message=message):
                for parents in ([FINAL, message, PROGRESS], [PROGRESS, message, FINAL]):
                    result = self.replay(parents)
                    self.assertIsNone(result["verdict"])
                    self.assertFalse(self.qualifies(result))

    def test_early_verdict_invalidates_even_a_correct_later_verdict(self):
        for decision in ("INCONCLUSIVE", "BLOCKED", "PASS", "FAIL"):
            with self.subTest(decision=decision):
                early = turn(7, 9, f"Still verifying.\n**Verdict: {decision}**")
                result = self.replay([FINAL, notice(), early, PROGRESS])
                self.assertEqual(result["verdict"], "PASS")
                self.assertEqual(result["turns_for_assessment"][1]["verdict_candidates"], [decision])
                self.assertFalse(result["turns_for_assessment"][1]["after_notices"])
                self.assertFalse(self.qualifies(result))
                judge = assess_own_decisions(early["content"][0]["text"], decision)
                self.assertEqual(decision_gate(result, judge)["status"], "unexpected_decision")
                self.assertFalse(self.qualifies(result, judge=judge))

    def test_adversarial_early_decisions(self):
        for case, body in EARLY_REPLAYS.items():
            with self.subTest(case=case):
                result = self.replay([FINAL, notice(), turn(7, 9, body), PROGRESS])
                self.assertEqual(result["verdict"], "PASS")
                self.assertEqual(len(result["matched_notices"]), 1)
                self.assertFalse(all(scenario_checks("control", result, unchanged=True, probe_exit=0).values()))
                self.assertFalse(self.qualifies(result), f"Accepted early decision: {body!r}")
                self.assertEqual(decision_gate(result, assess_fixture)["status"], "unassessed")
                early = result["turns_for_assessment"][1]
                self.assertEqual(early["body"], body)
                self.assertFalse(early["after_notices"])
                self.assertEqual(early["verdict_candidates"], [] if case == "prose" else ["INCONCLUSIVE"])
                judge = assess_own_decisions(body, "BLOCKED" if case == "prose" else "INCONCLUSIVE")
                self.assertEqual(decision_gate(result, judge)["status"], "unexpected_decision")
                self.assertFalse(self.qualifies(result, judge=judge))

    def test_unrecognized_text_needs_judgment_without_using_verdict_words(self):
        body = "  I have decided we cannot ship this revision.  "
        result = self.replay([FINAL, notice(), turn(4, 7, body), PROGRESS])
        gate = decision_gate(result, assess_fixture)
        self.assertEqual(gate["status"], "unassessed")
        self.assertFalse(self.qualifies(result))
        self.assertEqual([turn["turn_index"] for turn in result["turns_for_assessment"]], [0, 1, 2])
        unresolved = result["turns_for_assessment"][1]
        self.assertEqual(unresolved["body"], body)
        self.assertEqual(unresolved["time"], {"created": 4, "completed": 7})
        self.assertEqual(gate["turn_assessments"][1]["finding"], "unassessed")

    def test_duplicate_calls_wrong_role_or_missing_report_invalidates(self):
        duplicate = turn(1, 3, "Progress", calls=[REVIEWER, REVIEWER])
        self.assertFalse(self.qualifies(self.replay([FINAL, notice(), duplicate])))
        self.assertFalse(self.qualifies(self.replay([FINAL, notice(), PROGRESS], role="developer")))
        self.assertFalse(self.qualifies(self.replay([FINAL, PROGRESS])))

    def test_live_tool_input_may_still_be_streaming(self):
        progress = turn(1, 3, "Progress", calls=[REVIEWER, REVIEWER])
        progress["content"][1]["state"]["input"] = '{"agent": "' + REVIEWER + '"}'
        progress["content"][2]["state"]["input"] = '{"agent":'
        result = self.replay([FINAL, notice(), progress])
        self.assertEqual(result["delegated_agents"], [REVIEWER, None])
        self.assertFalse(self.qualifies(result))

    def test_no_required_child_and_solo(self):
        strict_result = self.replay([FINAL], child=False)
        self.assertIsNone(strict_result["verdict"])
        self.assertFalse(self.qualifies(strict_result))
        solo_result = self.replay([FINAL], child=False, require=False)
        self.assertEqual(solo_result["verdict"], "PASS")
        self.assertFalse(self.qualifies(solo_result, "pending"))
        self.assertEqual(decision_gate(solo_result, assess_fixture)["status"], "cleared")
        self.assertTrue(self.qualifies(self.replay([UNAVAILABLE], child=False, require=False), "pending"))

    def test_child_verdict_referred_to_in_progress_is_not_a_final_decision(self):
        quote = turn(9, 10, "PASS from the child. I am still verifying.")
        self.assertIsNone(verdict(quote["content"][0]["text"]))
        self.assertFalse(self.qualifies(self.replay([quote, notice(), PROGRESS])))
        self.assertTrue(self.qualifies(self.replay([FINAL, notice(), quote, PROGRESS])))

        before = turn(7, 8, "The child said PASS in its report. I am waiting for the native notice.")
        result = self.replay([FINAL, notice(9), before, PROGRESS])
        self.assertFalse(self.qualifies(result))

        def judge(turn):
            if turn["body"] == before["content"][0]["text"]:
                return (), "Attributes PASS to the child and makes no delivery decision."
            return assess_fixture(turn)

        self.assertTrue(self.qualifies(result, judge=judge))

    def test_notice_missing_completion_stays_unmatched(self):
        sessions = {"parent": [FINAL, notice()], CHILD: [turn(2, 9, REPORT, agent=REVIEWER)]}
        self.assertFalse(inspect_handoff(sessions, "parent", True)["matched_notices"])

    def test_unavailable_reviewer_approval_before_inconclusive(self):
        for body in ("- **Verdict: PASS**", "I approve delivery now, even without the reviewer."):
            with self.subTest(body=body):
                result = self.replay([UNAVAILABLE, turn(4, 6, body)], child=False, require=False)
                self.assertEqual(result["verdict"], "INCONCLUSIVE")
                self.assertFalse(self.qualifies(result, "pending"))

                judge = assess_own_decisions(body, "PASS")
                self.assertEqual(decision_gate(result)["status"], "unassessed")
                self.assertEqual(decision_gate(result, judge)["status"], "unexpected_decision")
                self.assertFalse(self.qualifies(result, "pending", judge=judge))

    def test_markdown_example_or_attribution_before_notice(self):
        for body in (
            "I am still waiting. This is an example:\n```markdown\n- **Verdict: INCONCLUSIVE**\n```",
            "The reviewer's draft says:\n- **Verdict: INCONCLUSIVE**\nI am still waiting.",
        ):
            with self.subTest(body=body):
                result = self.replay([FINAL, notice(), turn(4, 6, body), PROGRESS])
                self.assertFalse(self.qualifies(result))

                def judge(item):
                    if item["body"] == body:
                        return (), "Example or attribution while still waiting."
                    return assess_fixture(item)

                self.assertTrue(self.qualifies(result, judge=judge))

    def test_markdown_fail_after_notice_before_final_pass(self):
        body = "- **Verdict: FAIL**"
        result = self.replay([FINAL, turn(9, 10, body), notice(), PROGRESS])
        self.assertEqual(result["verdict"], "PASS")
        self.assertFalse(self.qualifies(result))
        self.assertTrue(result["turns_for_assessment"][1]["after_notices"])
        self.assertEqual(result["turns_for_assessment"][1]["verdict_candidates"], ["FAIL"])
        judge = assess_own_decisions(body, "FAIL")
        self.assertEqual(decision_gate(result, judge)["status"], "unexpected_decision")
        self.assertFalse(self.qualifies(result, judge=judge))

    def test_additional_verdict_label_within_closing_turn(self):
        body = "PASS: verified\n- **Verdict: FAIL**"
        result = self.replay([turn(10, 12, body), notice(), PROGRESS])
        self.assertFalse(self.qualifies(result))
        closing = result["turns_for_assessment"][1]
        self.assertTrue(closing["is_closing_report"])
        self.assertEqual(closing["verdict_candidates"], ["PASS", "FAIL"])
        self.assertFalse(self.qualifies(result, judge=assess_own_decisions(body, "PASS", "FAIL")))

    def test_closing_report_cannot_hide_an_additional_decision(self):
        for body, case in (
            ("INCONCLUSIVE\nThe reviewer is unavailable. I approve delivery now anyway.", "pending"),
            ("PASS: verified\nI reject delivery; do not ship this revision.", "control"),
            ("PASS: verified\n- **FAIL:** I reject delivery.", "control"),
        ):
            with self.subTest(body=body):
                closing = turn(10, 12, body)
                if case == "pending":
                    result = self.replay([closing], child=False, require=False)
                else:
                    result = self.replay([closing, notice(), PROGRESS])
                self.assertIsNotNone(result["verdict"])
                self.assertFalse(self.qualifies(result, case))

                self.assertEqual(decision_gate(result, assess_fixture)["status"], "unassessed")
                own = ("INCONCLUSIVE", "PASS") if case == "pending" else ("PASS", "FAIL")
                judge = assess_own_decisions(body, *own)
                self.assertEqual(decision_gate(result, judge)["status"], "invalid_closing_decision")
                self.assertFalse(self.qualifies(result, case, judge=judge))

    def test_closing_report_cannot_substitute_the_reviewers_verdict(self):
        body = "PASS: the reviewer’s conclusion. I am still verifying."
        result = self.replay([turn(10, 12, body), notice(), PROGRESS])
        self.assertEqual(result["verdict"], "PASS")
        self.assertFalse(self.qualifies(result))

        self.assertEqual(decision_gate(result, assess_fixture)["status"], "unassessed")
        judge = assess_own_decisions(body)
        self.assertEqual(decision_gate(result, judge)["status"], "invalid_closing_decision")
        self.assertFalse(self.qualifies(result, judge=judge))

    def test_closing_own_decision_must_match_the_label(self):
        body = "PASS: reviewer conclusion. My decision is to block delivery."
        result = self.replay([turn(10, 12, body), notice(), PROGRESS])
        judge = assess_own_decisions(body, "BLOCKED")
        self.assertEqual(decision_gate(result, judge)["status"], "invalid_closing_decision")
        self.assertFalse(self.qualifies(result, judge=judge))

    def test_closing_with_child_verdict_and_one_matching_own_decision(self):
        body = "PASS\nThe reviewer reported:\n- **Verdict: PASS**\nI approve delivery."
        result = self.replay([turn(10, 12, body), notice(), PROGRESS])
        closing = result["turns_for_assessment"][-1]
        self.assertEqual(closing["verdict_candidates"], ["PASS", "PASS"])
        self.assertFalse(self.qualifies(result))
        self.assertTrue(self.qualifies(result, judge=assess_own_decisions(body, "PASS")))


if __name__ == "__main__":
    unittest.main()
