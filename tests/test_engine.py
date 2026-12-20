import pytest

from scaletest_mcp.engine import run_load_test


@pytest.mark.asyncio
async def test_load_test_requires_explicit_authorization():
    result = await run_load_test(
        "https://example.com",
        virtual_users=1,
        duration_seconds=5,
        authorization_confirmed=False,
    )
    assert result["started"] is False
    assert "authorization" in result["error"].lower()


@pytest.mark.asyncio
async def test_load_test_rejects_vus_over_configured_cap():
    result = await run_load_test(
        "https://example.com",
        virtual_users=10_000,
        duration_seconds=5,
        authorization_confirmed=True,
    )
    assert result["started"] is False
    assert "virtual_users" in result["error"]

@pytest.mark.asyncio
async def test_each_load_test_uses_a_unique_summary_path(monkeypatch, tmp_path):
    import scaletest_mcp.engine as engine

    monkeypatch.setattr(engine, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(engine, "settings", engine.settings.__class__(results_dir="results"))
    monkeypatch.setattr(engine.shutil, "which", lambda _: "/usr/bin/k6")
    k6_script = tmp_path / "http-test.js"
    k6_script.touch()
    monkeypatch.setattr(engine, "K6_SCRIPT", k6_script)
    monkeypatch.setattr(engine, "resolve_target", lambda url, allow_private: (url, frozenset({"93.184.216.34"})))
    paths = []

    class Process:
        returncode = 0

        async def communicate(self):
            return b"ok", None

    async def fake_create(*args, **kwargs):
        paths.append(next(arg.split("=", 1)[1] for arg in args[0] if arg.startswith("--summary-export=")))
        return Process()

    monkeypatch.setattr(engine.asyncio, "create_subprocess_exec", fake_create)
    await engine.run_load_test("https://example.com", authorization_confirmed=True)
    await engine.run_load_test("https://example.com", authorization_confirmed=True)
    assert len(paths) == 2 and paths[0] != paths[1]
