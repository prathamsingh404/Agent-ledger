import shutil
from pathlib import Path

import pytest

from agentledger.failurelab.suite import verify_suite


def test_published_trace_recheck(tmp_path):
    sample = Path(__file__).resolve().parents[1] / "results" / "recovery-suite"
    for path in sample.glob("*.json"):
        shutil.copy(path, tmp_path)
    result = verify_suite(tmp_path, render=True)
    assert result["matched"] == 11
    page = (tmp_path / "index.html").read_text(encoding="utf8")
    assert "1 requests" not in page and "1 writes" not in page
    assert page.count("<details>") == 11 and "<script" not in page
    assert page == (sample / "index.html").read_text(encoding="utf8")
    (tmp_path / "case-06.json").write_text("{}")
    with pytest.raises(ValueError, match="changed trace 6"):
        verify_suite(tmp_path)
