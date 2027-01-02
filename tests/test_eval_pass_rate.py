import io
import json
import runpy
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch


SCRIPT = Path(__file__).resolve().parents[1] / "toolbench/tooleval/eval_pass_rate.py"


class PassRateTest(unittest.TestCase):
    def test_pass_rate_uses_requested_ids(self):
        rtl = Mock()
        evaluator = Mock()
        evaluator.check_is_solved.return_value = (rtl.AnswerStatus.Solved, "")
        evaluator.check_task_solvable.return_value = (rtl.TaskStatus.Solvable, "")
        evaluator.is_passed.return_value = rtl.AnswerPass.Passed
        evaluator.check_has_hallucination.return_value = False
        modules = {
            "evaluators": Mock(load_registered_automatic_evaluator=Mock(return_value=evaluator)),
            "evaluators.registered_cls.rtl": rtl,
            "utils": Mock(test_sets=["sample"], get_steps=lambda _: ([], "{'name': 'Finish'}")),
            "tqdm": Mock(tqdm=lambda items, **kwargs: items),
        }
        answer = {"query": "test", "available_tools": [], "answer": {}}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "model").mkdir()
            argv = [str(SCRIPT), "--converted_answer_path", tmp, "--test_ids", tmp,
                    "--save_path", tmp, "--reference_model", "model",
                    "--max_eval_threads", "1", "--evaluate_times", "1"]
            # Reuse the first result to exercise resume with a changed test subset.
            for ids, answers, expected in [
                (["a", "b"], ["a"], "0.5"),
                (["a"], ["a"], "1.0"),
                (["a"], [], "0.0"),
                (["b"], [], "0.0"),
                ([], [], "N/A"),
            ]:
                with self.subTest(ids=ids):
                    (root / "sample.json").write_text(json.dumps(dict.fromkeys(ids)))
                    (root / "model/sample.json").write_text(json.dumps(dict.fromkeys(answers, answer)))
                    output = io.StringIO()
                    with patch.dict(sys.modules, modules), patch.object(sys, "argv", argv), redirect_stdout(output):
                        runpy.run_path(str(SCRIPT), run_name="__main__")
                    self.assertEqual(output.getvalue().strip().split("Pass rate: ")[-1], expected)
