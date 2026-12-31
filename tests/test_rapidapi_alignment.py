import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from toolbench.inference.Downstream_tasks import rapidapi


class ToolAlignmentTest(unittest.TestCase):
    def test_missing_api_does_not_shift_later_tools(self):
        with tempfile.TemporaryDirectory() as root:
            category = Path(root, "weather")
            category.mkdir()
            query = {"query": "forecast", "api_list": []}
            descriptions = []
            for tool in ("alpha", "beta", "gamma"):
                api = {"name": "forecast", "description": "Forecast",
                       "required_parameters": [], "optional_parameters": []}
                category.joinpath(tool + ".json").write_text(json.dumps({
                    "tool_name": tool, "api_list": [api],
                }), encoding="utf-8")
                query["api_list"].append({
                    "category_name": "weather", "tool_name": tool,
                    "api_name": "missing" if tool == "beta" else "forecast",
                })
                descriptions.append([tool, tool + " description"])

            args = SimpleNamespace(
                tool_root_dir=root, toolbench_key="", rapidapi_key="",
                use_rapidapi_key=True, api_customization=False,
                max_observation_length=512, observ_compress_method="truncate",
            )
            env = rapidapi.rapidapi_wrapper(query, descriptions, None, args, process_id=1)
            self.assertEqual([f["name"] for f in env.functions],
                             ["forecast_for_alpha", "forecast_for_gamma", "Finish"])
            self.assertNotIn("beta description", env.task_description)
            self.assertIn("gamma description", env.task_description)
            with patch.object(rapidapi, "get_rapidapi_response",
                              return_value={"error": "", "response": "ok"}) as send:
                env.step(action_name="forecast_for_gamma", action_input="{}")
                self.assertEqual(send.call_args.args[0]["tool_name"], "gamma")
