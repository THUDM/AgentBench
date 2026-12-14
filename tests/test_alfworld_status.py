from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from agentrl.worker.typings import SampleStatus

from src.server.tasks.alfworld.task import ALFWorld


@pytest.mark.parametrize("first_turn", [
    {"role": "assistant", "content": "thinking"},
    {"tool_calls": [{"id": "bad", "function": {"arguments": "{"}}]},
])
def test_success_after_invalid_turn(first_turn):
    task = object.__new__(ALFWorld)
    task.max_step = 2
    task.env = Mock()
    task.env.reset_env.return_value = (["Room\n\nLook around."], {"admissible_commands": [["look"]]})
    task.env.step_env.return_value = (["Done."], [1], [True], {"won": [True]})
    session = Mock()
    valid = {"tool_calls": [{"id": "retry", "function": {"arguments": '{"action": "look"}'}}]}
    session.sync_action.side_effect = [
        SimpleNamespace(messages=[first_turn]),
        SimpleNamespace(messages=[valid]),
    ]

    reward, _, status = task.alfworld_run(session, object())

    assert reward == 1
    assert status == SampleStatus.COMPLETED

def test_invalid_turn_at_step_limit():
    task = object.__new__(ALFWorld)
    task.max_step = 1
    task.env = Mock()
    task.env.reset_env.return_value = (["Room\n\nLook around."], {})
    session = Mock()
    session.sync_action.return_value = SimpleNamespace(messages=[])

    reward, _, status = task.alfworld_run(session, object())

    assert reward == 0
    assert status == SampleStatus.TASK_LIMIT_REACHED
