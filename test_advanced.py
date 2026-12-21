import unittest,httpx
from fastapi.testclient import TestClient
from app import create_app
class UpstreamTests(unittest.TestCase):
    def test_read_retry_and_health(self):
        calls=[]
        def handler(r):
            calls.append(r.method)
            if r.url.path=="/health":return httpx.Response(200)
            return httpx.Response(503 if len(calls)==1 else 200)
        c=TestClient(create_app({"x":"http://x.local"},key="key",retries=1,transport=httpx.MockTransport(handler)))
        h={"x-api-key":"key"}
        self.assertEqual(c.get("/proxy/x/a",headers=h).status_code,200)
        self.assertEqual(calls,["GET","GET"])
        self.assertEqual(c.get("/operations/traffic",headers=h).json()["services"]["x"]["requests"],1)
        self.assertTrue(c.get("/operations/upstreams",headers=h).json()["x"]["healthy"])
    def test_write_never_retried_and_body_limit(self):
        calls=[]
        def handler(r):calls.append(r.method);return httpx.Response(503)
        c=TestClient(create_app({"x":"http://x.local"},key="key",retries=2,transport=httpx.MockTransport(handler)))
        h={"x-api-key":"key"}
        self.assertEqual(c.post("/proxy/x/a",headers=h).status_code,503)
        self.assertEqual(calls,["POST"])
        self.assertEqual(c.post("/proxy/x/a",headers=h,content=b"x"*1048577).status_code,413)
