"""Checks that run without an API key or internet.

    python tests/test_offline.py

A stand-in for the language model plays two roles: a "good" model that follows the rules,
and a "bad" model that ignores them. The first proves the tools and the agent loop work
end to end. The second proves the evaluation catches wrong answers.
"""
import json
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import evaluate as ev
import pitt_agent
import pitt_tools as tools


class StandInModel:
    """Imitates the model's replies: three tool calls, then a final answer."""

    def __init__(self, behave_well=True):
        self.behave_well = behave_well
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, model, max_tokens, system, tools, messages):
        facts = json.loads(messages[0]["content"].split("Call record:\n")[1].split("\n\nWhat should")[0])
        results = [json.loads(block["content"]) for m in messages[1:] if m["role"] == "user"
                   for block in m["content"] if block["type"] == "tool_result"]
        if len(results) == 0:
            return self._tool("get_risk_score", {"call_number": facts["call_number"]})
        if len(results) == 1:
            return self._tool("get_area_history", {"neighborhood": facts["neighborhood"], "hour": facts["hour"]})
        if len(results) == 2:
            return self._tool("search_guidance", {"query": "what an alert means for dispatch"})
        risk, area, guidance = results[0], results[1], results[2]
        document = guidance["passages"][0]["document"]
        label = pitt_agent.expected_recommendation(risk["alert"], area.get("slow_area", False))
        if not self.behave_well:
            label = "STANDARD" if label != "STANDARD" else "BACKUP"
            text = (f"RECOMMENDATION: {label}\nRISK: 12% (alert cut-off 49%)\nWHY:\n"
                    "- About 97 units are free nearby.\nNOTE: None.")
        else:
            text = (f"RECOMMENDATION: {label}\nRISK: {risk['risk_score_percent']}% "
                    f"(alert cut-off {risk['alert_cutoff_percent']}%)\nWHY:\n"
                    f"- {area['neighborhood_late_percent']}% of calls in {area['neighborhood']} were late in 2022-2024.\n"
                    f"- {facts['ambulances_busy']} ambulances are already busy.\n"
                    f"POLICY: {document}: dispatch should consider sending backup early.\n"
                    "NOTE: PITT predicts risk and the dispatcher decides.")
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)], stop_reason="end_turn")

    def _tool(self, name, arguments):
        block = SimpleNamespace(type="tool_use", id=f"toolu_{name}", name=name, input=arguments)
        return SimpleNamespace(content=[block], stop_reason="tool_use")


def main():
    calls = tools.load_sample_calls()
    assert len(calls) == 12, "expected 12 sample calls"

    # Tools
    first = calls.index[0]
    risk = tools.get_risk_score(first)
    assert 0 <= risk["risk_score_percent"] <= 100 and isinstance(risk["alert"], bool)
    assert "error" in tools.get_risk_score("000")
    area = tools.get_area_history(calls.loc[first, "neighborhood"], calls.loc[first, "hour"])
    assert "neighborhood_late_percent" in area
    assert "error" in tools.get_area_history("Nowhere", 3)
    assert tools.search_guidance("equity floor slow area")["passages"][0]["document"] == "Equity floor for slow areas"
    assert tools.search_guidance("zzzz qqqq")["passages"] == []
    assert "error" in tools.run_tool("no_such_tool", {})
    assert "actual_late" not in tools.call_facts(first), "the outcome must never reach the model"
    assert "upgraded" in tools.call_facts(first)["initial_priority_note"], "call 1 was upgraded from priority 2"
    print("Tools: OK")

    # Agent loop with a well-behaved stand-in: every check should pass.
    # Results go to a temporary folder, so the saved answers in outputs/ are never overwritten.
    scratch = tempfile.mkdtemp()
    good = ev.evaluate(client=StandInModel(True), model="stand-in", verbose=False, out_dir=scratch)
    assert good["all_checks_pass"].all(), good[["call_number", "all_checks_pass"]]
    assert set(good["recommended"]) == {"BACKUP", "REVIEW", "STANDARD"}, "sample should cover all three outcomes"
    print(f"Agent loop: OK ({len(good)} calls, {int(good['tool_calls'].sum())} tool calls)")

    # Badly behaved stand-in: the checks should catch it on every call
    bad = ev.evaluate(client=StandInModel(False), model="stand-in", verbose=False, out_dir=scratch)
    assert not bad["recommendation_matches_rule"].any()
    assert not bad["no_unsupported_numbers"].any()
    assert not bad["cites_retrieved_document"].any()
    assert not bad["all_checks_pass"].any()
    print("Evaluation catches wrong answers: OK")
    print("\nAll offline checks passed.")


if __name__ == "__main__":
    main()
