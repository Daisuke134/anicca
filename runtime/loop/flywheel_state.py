"""T-A2: Persistent Flywheel Loop State for 24/7 autonomous execution."""
from dataclasses import asdict, dataclass, field
import json
from pathlib import Path

DEFAULT_STATE_PATH = Path(__file__).resolve().parents[2] / 'state' / 'flywheel-loop-state.json'


@dataclass
class FlywheelLoopState:
    completed_tasks: list[str] = field(default_factory=list)
    active_prs: list[int] = field(default_factory=list)
    last_verified_commit: str = ''
    consecutive_noop_cycles: int = 0
    schema_version: str = 'v1'


def load_loop_state(path: Path | str = DEFAULT_STATE_PATH) -> FlywheelLoopState:
    target = Path(path)
    if not target.exists():
        return FlywheelLoopState()
    raw = json.loads(target.read_text(encoding='utf-8'))
    return FlywheelLoopState(
        completed_tasks=list(raw.get('completed_tasks') or []),
        active_prs=list(raw.get('active_prs') or []),
        last_verified_commit=str(raw.get('last_verified_commit') or ''),
        consecutive_noop_cycles=int(raw.get('consecutive_noop_cycles') or 0),
        schema_version=str(raw.get('schema_version') or 'v1'),
    )


def save_loop_state(state: FlywheelLoopState, path: Path | str = DEFAULT_STATE_PATH) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(asdict(state), indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def record_cycle_result(
    state: FlywheelLoopState,
    *,
    task_id: str | None,
    commit_sha: str,
    noop: bool,
) -> FlywheelLoopState:
    completed = list(state.completed_tasks)
    if task_id and task_id not in completed and not noop:
        completed.append(task_id)
    return FlywheelLoopState(
        completed_tasks=completed,
        active_prs=list(state.active_prs),
        last_verified_commit=commit_sha or state.last_verified_commit,
        consecutive_noop_cycles=(state.consecutive_noop_cycles + 1) if noop else 0,
        schema_version=state.schema_version,
    )


def should_stop_as_noop(state: FlywheelLoopState, *, max_noop_cycles: int = 2) -> bool:
    return state.consecutive_noop_cycles >= max_noop_cycles
