import json
from types import SimpleNamespace

import pytest

from toolbench.inference.Downstream_tasks.rapidapi import rapidapi_wrapper


@pytest.fixture
def env():
    args = SimpleNamespace(
        tool_root_dir="", toolbench_key="", rapidapi_key="", use_rapidapi_key=False,
        api_customization=False, max_observation_length=1024, observ_compress_method="",
    )
    return rapidapi_wrapper({"query": "test", "api_list": []}, [], None, args)


@pytest.mark.parametrize("payload", [
    None, [], "give_answer",
    {"return_type": "give_answer", "final_answer": None},
    {"return_type": "give_answer", "final_answer": []},
    {"return_type": "give_answer", "final_answer": "  "},
])
def test_invalid_finish_allows_retry(env, payload):
    _, code = env.step(action_name="Finish", action_input=json.dumps(payload))
    assert code == 2
    assert not env.check_success()

    valid = {"return_type": "give_answer", "final_answer": "0"}
    _, code = env.step(action_name="Finish", action_input=json.dumps(valid))
    assert code == 3
    assert env.check_success()


def test_restart_needs_no_final_answer(env):
    _, code = env.step(action_name="Finish", action_input='{"return_type":"give_up_and_restart"}')
    assert code == 4
    assert not env.check_success()
