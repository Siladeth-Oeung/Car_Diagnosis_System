import unittest

from app.engine.inference import (
    ancestors, clamp01, evaluate_rule, expand_observations, run_inference,
)

PARENTS = {
    "f1": "starting_symptom",
    "starting_symptom": "starting_issue",
    "starting_issue": "engine_problem",
}


class ClampTests(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(clamp01(-1), 0.0)
        self.assertEqual(clamp01(1), 1.0)
        self.assertEqual(clamp01("0.4"), 0.4)

    def test_percentage_and_garbage(self):
        self.assertEqual(clamp01(50), 0.5)
        self.assertEqual(clamp01("abc"), 0.0)
        self.assertEqual(clamp01(None), 0.0)


class TaxonomyTests(unittest.TestCase):
    def test_ancestors_chain(self):
        self.assertEqual(list(ancestors("f1", PARENTS)), ["starting_symptom", "starting_issue", "engine_problem"])

    def test_cycle_does_not_loop_forever(self):
        self.assertEqual(list(ancestors("a", {"a": "b", "b": "a"})), ["b", "a"])

    def test_expand_takes_max(self):
        out = expand_observations({"f1": 0.6, "starting_symptom": 0.9}, PARENTS)
        self.assertEqual(out["starting_symptom"], 0.9)
        self.assertEqual(out["engine_problem"], 0.9)

    def test_expand_without_taxonomy(self):
        self.assertEqual(expand_observations({"f1": 1.0}, {}), {"f1": 1.0})


class RuleTests(unittest.TestCase):
    def test_fires_with_min_times_certainty(self):
        fired, conf = evaluate_rule({"conditions": ["a", "b"], "certainty": 0.9}, {"a": 1.0, "b": 0.5})
        self.assertTrue(fired)
        self.assertAlmostEqual(conf, 0.45)

    def test_missing_condition_blocks(self):
        self.assertEqual(evaluate_rule({"conditions": ["a", "b"]}, {"a": 1.0}), (False, 0.0))

    def test_no_conditions(self):
        self.assertEqual(evaluate_rule({"conditions": []}, {"a": 1.0}), (False, 0.0))

    def test_run_inference_sorts_and_expands(self):
        rules = [
            {"id": "r1", "conditions": ["f1"], "conclusion": "x", "certainty": 0.5},
            {"id": "r2", "conditions": ["starting_issue"], "conclusion": "y", "certainty": 0.9},
        ]
        results, expanded = run_inference(rules, {"f1": 1.0}, PARENTS)
        self.assertEqual([r["rule_id"] for r in results], ["r2", "r1"])
        self.assertIn("engine_problem", expanded)
        self.assertEqual(results[0]["severity"], "medium")


if __name__ == "__main__":
    unittest.main()
