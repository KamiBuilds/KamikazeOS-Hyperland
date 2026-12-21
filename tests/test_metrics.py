import importlib.util, json, os, pathlib, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
FILE=pathlib.Path(__file__).resolve().parents[1]/"bin"/"metrics.py"
spec=importlib.util.spec_from_file_location("metrics",FILE)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(204); self.end_headers()
    def log_message(self,*args): pass
class Tests(unittest.TestCase):
    def test_metrics(self):
        d=m.collect()
        self.assertTrue(0<=d["cpu"]<=100)
        self.assertTrue(0<=d["ram"]<=100)
        self.assertTrue(d["disks"])
        self.assertGreaterEqual(d["rx"],0)
        json.dumps(d)
    def test_disabled(self):
        self.assertEqual(m.probe({"name":"x","url":"https://example.invalid","enabled":False})["status"],"Not configured")
    def test_invalid(self):
        self.assertEqual(m.probe({"name":"x","url":"file:///etc/passwd","enabled":True})["status"],"Unreachable")
    def test_http(self):
        server=HTTPServer(("127.0.0.1",0),Handler)
        thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
        try:
            d=m.probe({"name":"local","url":f"http://127.0.0.1:{server.server_port}","enabled":True})
            self.assertEqual(d["status"],"HTTP 204")
        finally: server.shutdown(); server.server_close()
if __name__=="__main__": unittest.main()
