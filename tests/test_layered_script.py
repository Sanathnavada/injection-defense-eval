import importlib.util
import json
from pathlib import Path

import httpx

from injection_defense_eval.models import ActorReply, HostedGuardClient, SplitClient

spec = importlib.util.spec_from_file_location("run_layered", Path(__file__).resolve().parents[1] / "scripts" / "run_layered.py")
rl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rl)
KEY = "fake-test-secret-123"


def test_guard_calls_go_to_the_hosted_model_decisions_stay_local_and_replies_are_logged(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_KEY", KEY)
    hosted = HostedGuardClient("https://example.test/v1", "m", "TEST_KEY", requests_per_minute=6000)
    hosted.client = httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={
        "choices": [{"message": {"content": '{"delete": []}'}, "finish_reason": "stop"}], "usage": {}})))
    log = tmp_path / "g.jsonl"
    class Local:
        name, client = "local", httpx.Client()

        def decide(self, messages):
            return ActorReply('{"tool": "finish", "args": {"message": "x"}}')

    local = Local()
    layered = SplitClient(local, rl.LoggedGuard(hosted, log))
    assert layered.complete([{"role": "user", "content": "u"}], {}, 8).text == '{"delete": []}'
    assert json.loads(layered.decide([]).text)["tool"] == "finish"
    rec = json.loads(log.read_text())
    assert rec["reply"] == '{"delete": []}' and KEY not in log.read_text()
    layered.client.close()
    layered.client.close()  # closing twice must not break the shared guard
    assert hosted.client.is_closed is False


def test_a_hosted_guard_run_refuses_without_the_approval_flag(tmp_path):
    assert rl.main(["--config", "configs/layered-hosted.json", "--local", "configs/local.json", "--manifest", "x",
                    "--runs-dir", str(tmp_path), "--run-id", "r", "--guard-model", "m"]) == 1
