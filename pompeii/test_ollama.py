"""Offline tests for configurable Ollama inference."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

import school as g
from serve import Clock


@contextmanager
def fake_ollama(status=200, decision=None):
    requests=[]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_POST(self):
            payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            requests.append((self.path,payload))
            fields=payload["format"]["properties"]
            choice=decision if decision is not None else {
                "action":fields["action"]["enum"][0],
                "target":fields["target"]["enum"][0],
                "words":"A test choice.",
            }
            response=json.dumps({"message":{"content":json.dumps(choice)}}).encode()
            self.send_response(status)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}",requests
        finally:
            server.shutdown()
            thread.join()


class OllamaTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{},clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_defaults(self):
        self.assertEqual(g.configured_model(),"gemma3:12b")
        endpoint=g.ollama_endpoint()
        self.assertEqual((endpoint.scheme,endpoint.hostname,endpoint.port),("http","127.0.0.1",11434))
        self.assertEqual(g.fresh(70)["mode"],"gemma3:12b")

    def test_custom_endpoint_and_model(self):
        with fake_ollama() as (base_url,requests):
            with patch.dict(os.environ,{"POMPEII_BASE_URL":base_url+"/ollama/","POMPEII_MODEL":"gemma3:4b"}):
                s=g.fresh(70)
                g.advance(s)
                self.assertEqual(s["calls"],1)
                self.assertEqual(len(requests),1)
                path,payload=requests[0]
                self.assertEqual(path,"/ollama/api/chat")
                self.assertEqual(payload["model"],"gemma3:4b")
                self.assertFalse(payload["stream"])
                self.assertEqual(set(payload["format"]["required"]),{"action","target","words"})

    def test_https_uses_tls_connection(self):
        with patch.dict(os.environ,{"POMPEII_BASE_URL":"https://ollama.example.test"}):
            s=g.fresh(70)
            with patch.object(g.http.client,"HTTPSConnection") as connection:
                actions,peers=g.choice_set(s)
                decision={"action":actions[0],"target":g.NAMES[peers[0]] if peers else "None","words":""}
                response=connection.return_value.getresponse.return_value
                response.status=200
                response.read.return_value=json.dumps({"message":{"content":json.dumps(decision)}}).encode()
                g.infer(s)
                connection.assert_called_once_with("ollama.example.test",None,timeout=180)
                self.assertEqual(connection.return_value.request.call_args.args[:2],("POST","/api/chat"))

    def test_saved_model_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            clock=Clock(Path(folder))
            original=clock.key
            with fake_ollama() as (base_url,requests):
                with patch.dict(os.environ,{"POMPEII_BASE_URL":base_url,"POMPEII_MODEL":"gemma3:4b"}):
                    clock=Clock(Path(folder))
                    self.assertEqual(clock.s["mode"],"gemma3:12b")
                    self.assertEqual(clock.data(None)["default_model"],"gemma3:4b")
                    g.advance(clock.s)
                    self.assertEqual(requests[0][1]["model"],"gemma3:12b")
                    with self.assertRaises(ValueError):
                        clock.command(dict(op="new",mode="unconfigured",seed=70,interval=28))
                    clock.command(dict(op="new",mode="gemma3:4b",seed=70,interval=28))
                    self.assertEqual(clock.s["mode"],"gemma3:4b")
                    g.advance(clock.s)
                    self.assertEqual(requests[1][1]["model"],"gemma3:4b")
                    clock.command(dict(op="resume",key=original))
                    self.assertEqual(clock.s["mode"],"gemma3:12b")

    def test_rules_do_not_use_inference(self):
        with patch.dict(os.environ,{"POMPEII_MODEL":"custom:latest"}):
            with patch.object(g,"infer") as infer:
                g.advance(g.fresh(70,"Rules"))
                infer.assert_not_called()

    def test_invalid_configuration(self):
        for url in ("", "localhost:11434", "ftp://localhost", "http://",
                    "http://host:bad", "http://host:0", "http://host:65536",
                    "http://name:password@host", "http://host?a=1",
                    "http://host/#fragment", "http://bad host"):
            with self.subTest(url=url), patch.dict(os.environ,{"POMPEII_BASE_URL":url}):
                with self.assertRaisesRegex(ValueError,"POMPEII_BASE_URL"):
                    g.ollama_endpoint()
        for model in ("", "  ", "Rules"):
            with self.subTest(model=model), patch.dict(os.environ,{"POMPEII_MODEL":model}):
                with self.assertRaisesRegex(ValueError,"POMPEII_MODEL"):
                    g.configured_model()

    def test_invalid_response_does_not_advance(self):
        with fake_ollama(decision={"action":"invalid","target":"None","words":""}) as (base_url,_):
            with patch.dict(os.environ,{"POMPEII_BASE_URL":base_url,"POMPEII_MODEL":"gemma3:4b"}):
                s=g.fresh(70)
                before=json.dumps(s)
                with self.assertRaisesRegex(RuntimeError,"gemma3:4b returned an incomplete choice"):
                    g.advance(s)
                self.assertEqual(json.dumps(s),before)

    def test_connection_error_does_not_advance(self):
        with patch.dict(os.environ,{"POMPEII_BASE_URL":"http://other-host:11434"}):
            with patch.object(g.http.client,"HTTPConnection") as connection:
                connection.return_value.request.side_effect=OSError("connection refused")
                s=g.fresh(70)
                before=json.dumps(s)
                with self.assertRaisesRegex(RuntimeError,"No reply from Ollama at http://other-host:11434"):
                    g.advance(s)
                self.assertEqual(json.dumps(s),before)
                connection.return_value.close.assert_called_once()

    def test_missing_model_mentions_actual_tag(self):
        with fake_ollama(status=404) as (base_url,_):
            with patch.dict(os.environ,{"POMPEII_BASE_URL":base_url,"POMPEII_MODEL":"gemma3:4b"}):
                s=g.fresh(70)
                before=json.dumps(s)
                with self.assertRaisesRegex(RuntimeError,"pull gemma3:4b"):
                    g.advance(s)
                self.assertEqual(json.dumps(s),before)


if __name__=="__main__":
    unittest.main()
