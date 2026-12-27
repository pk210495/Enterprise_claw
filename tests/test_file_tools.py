from pathlib import Path

import pytest

from config import config
from tools import file_tools
from tools.file_tools import _is_protected, _safe_path


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    ws = tmp_path / "workspace"
    ws.mkdir()
    monkeypatch.setattr(config.workspace, "path", ws)
    return ws


def test_paths_inside_the_workspace_are_allowed(workspace):
    target, err = _safe_path("notes/plan.md")
    assert err is None and target == workspace / "notes" / "plan.md"


@pytest.mark.parametrize("rel", ["../secret.md", "../../etc/passwd", "/etc/hosts"])
def test_traversal_out_of_the_workspace_is_blocked(workspace, rel):
    _, err = _safe_path(rel)
    assert err and "outside workspace" in err


def test_a_sibling_directory_sharing_the_prefix_is_blocked(workspace):
    """Regression: a string prefix check let 'workspace_evil' through."""
    (workspace.parent / "workspace_evil").mkdir()
    _, err = _safe_path("../workspace_evil/x.md")
    assert err and "outside workspace" in err


def test_disallowed_extensions_are_refused(workspace):
    _, err = _safe_path("run.sh")
    assert err and "not allowed" in err


def test_constitution_and_core_skills_are_protected():
    assert _is_protected(config.security_path)
    assert _is_protected(config.core_skills_dir / "coding.md")
    assert not _is_protected(config.custom_skills_dir / "mine.md")
    sibling = Path(str(config.core_skills_dir) + "_copy") / "x.md"
    assert not _is_protected(sibling)


async def test_write_tool_refuses_traversal(workspace):
    tool = file_tools.WriteFileTool()
    res = await tool.execute(path="../escape.md", content="x")
    assert not res.success
    assert not (workspace.parent / "escape.md").exists()
