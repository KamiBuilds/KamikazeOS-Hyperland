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
    def test_http_states(self):
        class Service(Handler):
            def do_HEAD(self):
                code=int(self.path[1:])
                self.send_response(code)
                if code==302:self.send_header('Location','/503')
                self.end_headers()
            def do_GET(self):
                self.send_response(200);self.end_headers()
        with HTTPServer(('127.0.0.1',0),Service) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                for code,state in [(204,'Up'),(302,'Redirect'),(401,'Protected'),(403,'Protected'),(404,'Check URL'),(405,'Up'),(501,'Up'),(503,'Down')]:
                    row=m.probe(dict(enabled=True,url=f'http://127.0.0.1:{server.server_port}/{code}'))
                    self.assertEqual(row['health'],state)
            finally:server.shutdown();thread.join()
        self.assertEqual(m.probe(dict(enabled=True,url=f'http://127.0.0.1:{server.server_port}'))['health'],'Down')
    def test_legacy_services(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp, patch.object(m,'BASE',pathlib.Path(tmp)):
            (m.BASE/'services.json').write_text('[{"name":"Pterodactyl"},{"name":"Gitea"}]')
            self.assertEqual([x['name'] for x in m.services()],['Gitea'])
if __name__=="__main__": unittest.main()
