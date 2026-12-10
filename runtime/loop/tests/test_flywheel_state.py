"""TDD tests for T-A2: Persistent Flywheel Loop State."""
import json
import tempfile
import unittest
from pathlib import Path

from runtime.loop.flywheel_state import (
    DEFAULT_STATE_PATH,
    FlywheelLoopState,
    load_loop_state,
    record_cycle_result,
    save_loop_state,
    should_stop_as_noop,
)


class FlywheelLoopStateTest(unittest.TestCase):
    def test_roundtrip_and_noop_stop_condition(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'flywheel-loop-state.json'
            state = FlywheelLoopState(
                completed_tasks=['Spec-1', 'Spec-2'],
                active_prs=[9746, 9747],
                last_verified_commit='abc1234',
                consecutive_noop_cycles=0,
            )
            save_loop_state(state, path)
            loaded = load_loop_state(path)
            self.assertEqual(loaded.completed_tasks, ['Spec-1', 'Spec-2'])
            self.assertFalse(should_stop_as_noop(loaded))

            updated = record_cycle_result(loaded, task_id=None, commit_sha='abc1234', noop=True)
            self.assertEqual(updated.consecutive_noop_cycles, 1)
            updated2 = record_cycle_result(updated, task_id=None, commit_sha='abc1234', noop=True)
            self.assertTrue(should_stop_as_noop(updated2, max_noop_cycles=2))

            updated3 = record_cycle_result(updated2, task_id='T-A2', commit_sha='def5678', noop=False)
            self.assertEqual(updated3.consecutive_noop_cycles, 0)
            self.assertIn('T-A2', updated3.completed_tasks)

    def test_repo_default_state_file_is_valid_json(self):
        self.assertTrue(DEFAULT_STATE_PATH.exists())
        data = json.loads(DEFAULT_STATE_PATH.read_text(encoding='utf-8'))
        self.assertIn('completed_tasks', data)
        self.assertIn('active_prs', data)


if __name__ == '__main__':
    unittest.main()
