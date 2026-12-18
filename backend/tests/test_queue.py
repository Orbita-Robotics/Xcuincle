import pytest

from app.operator.queue import APPROVED, DONE, PENDING, RUNNING, ProgramQueue, QueueError


def test_flow_pending_approved_running_done(example):
    q = ProgramQueue()
    item = q.submit(example)
    assert item.status == PENDING
    q.approve(item.id)
    q.mark_running(item.id)
    assert q.get(item.id).status == RUNNING
    q.finish(item.id, DONE)
    assert q.get(item.id).status == DONE


def test_cannot_run_unapproved_or_approve_twice(example):
    q = ProgramQueue()
    item = q.submit(example)
    with pytest.raises(QueueError):
        q.mark_running(item.id)
    q.approve(item.id)
    with pytest.raises(QueueError):
        q.approve(item.id)
    assert q.get(item.id).status == APPROVED


def test_unknown_id(example):
    with pytest.raises(QueueError) as exc:
        ProgramQueue().get("nope")
    assert exc.value.code == "not_found"
