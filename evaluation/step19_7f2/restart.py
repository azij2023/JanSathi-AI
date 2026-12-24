"""Actual loopback restarts with one synthetic browser owner and disposable SQLite."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import socket
import sys
import json
import httpx

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify_step19_7e_restart import server


def turn(client, message, sid=None, **fields):
    return client.post("/api/v1/chat", json=dict(message=message, language="hinglish",
                       session_id=sid, local_only=True, **fields))


def main():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"disposable.db"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        os.environ["CITIZEN_SERVICE_MODE"] = "public"
        with server(port, path) as (client, first):
            sid = turn(client, "Uske liye koi scholarship hai ya nahi?").raise_for_status().json()["session_id"]
            base = "/api/v1/sessions/" + sid
            entry = client.post(base + "/save", json={"consent": True}).raise_for_status().json()
            selection = dict(question_id=entry["expected_answer"]["question_id"], value="west_bengal")
            cookies = httpx.Cookies(client.cookies)
        os.environ["CITIZEN_SERVICE_MODE"] = "competition"
        with server(port, path) as (client, second):
            client.cookies.update(cookies)
            assert sid not in client.get("/api/v1/sessions").text
            assert client.get(base + "/report").status_code == 404
            assert client.post(base + "/resume").status_code == 404
            assert client.post(base + "/save", json={"consent": True}).status_code == 404
            assert turn(client, "West Bengal", sid, selection=selection, revision=1).status_code == 404
            assert turn(client, "Details", sid, revision=1).status_code == 404
            client.delete(base)
            for text in ("Usamedal ye koee scholarship hai yaa nahi", "Uske liye koi scholarship hai ya nahi?"):
                answer = turn(client, text).raise_for_status()
                assert "svmcm" not in answer.text.lower() and not answer.json()["public_scholarship"]
                assert answer.json()["response_type"] == "knowledge_unavailable"
            other = answer.json()["session_id"]
            other_path = "/api/v1/sessions/" + other
            client.post(other_path + "/save", json={"consent": True}).raise_for_status()
        os.environ["CITIZEN_SERVICE_MODE"] = "public"
        with server(port, path) as (client, third):
            assert client.post(base + "/resume").status_code == 404
            client.cookies.update(cookies)
            assert other not in client.get("/api/v1/sessions").text
            assert client.get(other_path + "/report").status_code == 404
            assert client.post(other_path + "/resume").status_code == 404
            resumed = client.post(base + "/resume").raise_for_status().json()
            assert resumed["public_scholarship"]["mode"] == "public"
            assert turn(client, "West Bengal", sid, selection=selection, revision=resumed["revision"]).status_code == 409
            client.delete(base).raise_for_status()
            assert client.get(base + "/report").status_code == 404
        result = {"startup_ms": [first, second, third], "scopes": ["public", "competition", "public"],
                  "saved_isolation": True, "stale_choice_blocked": True, "no_pack_followups": 2}
        (HERE/"restart.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    main()
