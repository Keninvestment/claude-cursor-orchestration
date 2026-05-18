"""run_parallel の起動競合対策テスト (#1768).

cursor-agent を実起動せず、run_task をモックして
stagger 投入・即時失敗タスクの逐次リトライ挙動を検証する。
"""
from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cursor_dispatch  # noqa: E402


def _ok(task_id: str) -> dict:
    return {"task_id": task_id, "success": True, "event_count": 12,
            "errors": [], "text": "done", "exit_code": 0}


def _immediate_fail(task_id: str) -> dict:
    """event 0 件 + 非ゼロ exit = 起動競合の即時失敗。"""
    return {"task_id": task_id, "success": False, "event_count": 0,
            "errors": [], "text": "", "exit_code": 1}


def test_immediate_fail_is_retried_sequentially() -> None:
    """即時失敗タスクは逐次リトライされ、成功すれば結果が差し替わる。"""
    calls: list[str] = []

    def fake_run_task(*, prompt, workspace, model, force, timeout, task_id):
        calls.append(task_id)
        # 初回 t1 は即時失敗、リトライ(2回目)で成功
        if task_id == "t1" and calls.count("t1") == 1:
            return _immediate_fail("t1")
        return _ok(task_id)

    with patch.object(cursor_dispatch, "run_task", side_effect=fake_run_task), \
         patch.object(cursor_dispatch.time, "sleep") as mock_sleep:
        result = cursor_dispatch.run_parallel(
            tasks=["task A", "task B"], workspace="/tmp", stagger_seconds=4.0,
        )

    assert result["summary"]["succeeded"] == 2
    assert result["summary"]["failed"] == 0
    assert calls.count("t1") == 2  # 初回 + リトライ
    mock_sleep.assert_called_once_with(4.0)  # stagger が指定秒数で呼ばれている


def test_no_retry_when_all_succeed() -> None:
    """全タスク成功時はリトライしない。"""
    calls: list[str] = []

    def fake_run_task(*, prompt, workspace, model, force, timeout, task_id):
        calls.append(task_id)
        return _ok(task_id)

    with patch.object(cursor_dispatch, "run_task", side_effect=fake_run_task), \
         patch.object(cursor_dispatch.time, "sleep"):
        result = cursor_dispatch.run_parallel(
            tasks=["a", "b", "c"], workspace="/tmp",
        )

    assert result["summary"]["succeeded"] == 3
    assert sorted(calls) == ["t0", "t1", "t2"]  # 並列完了順は非決定的
    assert len(calls) == 3  # リトライなし


def test_fail_with_events_is_not_retried() -> None:
    """event がある失敗 (実行はされたが失敗) は起動競合ではないのでリトライしない。"""
    calls: list[str] = []

    def fake_run_task(*, prompt, workspace, model, force, timeout, task_id):
        calls.append(task_id)
        return {"task_id": task_id, "success": False, "event_count": 30,
                "errors": ["real error"], "text": "", "exit_code": 1}

    with patch.object(cursor_dispatch, "run_task", side_effect=fake_run_task), \
         patch.object(cursor_dispatch.time, "sleep"):
        result = cursor_dispatch.run_parallel(tasks=["a"], workspace="/tmp")

    assert result["summary"]["failed"] == 1
    assert calls == ["t0"]  # リトライされていない


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
