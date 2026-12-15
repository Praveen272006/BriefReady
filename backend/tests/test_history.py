import os
import tempfile

from app import history


def test_project_baseline_versions_restore_and_approval(monkeypatch):
    with tempfile.TemporaryDirectory() as folder:
        monkeypatch.setattr(history, "DB_PATH", __import__("pathlib").Path(folder) / "test.db")
        history.init_db()
        project = history.create_project("Demo", "Build a website for a bakery", "Initial brief", {"items": ["login"]})
        assert project["current_version"] == 1
        project = history.save_version(project["id"], "Updated brief", {"items": ["login", "payments"]}, "Added payments")
        assert project["current_version"] == 2
        assert len(project["versions"]) == 2
        assert project["versions"][0]["snapshot"]["items"] == ["login", "payments"]
        project = history.set_approval(project["id"], "approved")
        assert project["approval_status"] == "approved"
        assert history.list_projects()[0]["version_count"] == 2
