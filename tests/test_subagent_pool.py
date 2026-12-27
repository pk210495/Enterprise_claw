import asyncio

import pytest

from agent import subagent_pool as sp
from agent.subagent import SubagentResult


class FakeAgent:
    running = 0
    peak = 0

    def __init__(self, task, provider):
        self.task = task

    async def run(self):
        FakeAgent.running += 1
        FakeAgent.peak = max(FakeAgent.peak, FakeAgent.running)
        await asyncio.sleep(0.01)
        FakeAgent.running -= 1
        if self.task.id == "boom":
            raise RuntimeError("provider timeout")
        return SubagentResult(id=self.task.id, success=True, result=f"done {self.task.instruction}")


@pytest.fixture
def pool(monkeypatch):
    monkeypatch.setattr(sp, "SubAgent", FakeAgent)
    p = sp.SubagentPool()
    p._max_concurrent = 2

    class Provider:
        name = "fake"

    async def provider():
        return Provider()
    monkeypatch.setattr(p, "_resolve_provider", provider)
    FakeAgent.running = FakeAgent.peak = 0
    return p


async def test_one_failure_does_not_kill_the_others(pool):
    res = await pool.run_all([{"id": "a", "instruction": "x"}, {"id": "boom", "instruction": "y"},
                              {"id": "c", "instruction": "z"}])
    by_id = {r["id"]: r for r in res}
    assert by_id["a"]["success"] and by_id["c"]["success"]
    assert not by_id["boom"]["success"] and "timeout" in by_id["boom"]["error"]


async def test_concurrency_is_capped(pool):
    await pool.run_all([{"id": str(i), "instruction": "x"} for i in range(6)])
    assert FakeAgent.peak == 2
