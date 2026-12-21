import unittest,httpx
from fastapi.testclient import TestClient
from app import create_app
class ResilienceTests(unittest.TestCase):
 def test_circuit(self):
  c=TestClient(create_app({"s":"http://s.local"},key="k",failure_threshold=2,transport=httpx.MockTransport(lambda r:httpx.Response(503))))
  h={"x-api-key":"k"}
  for _ in range(2):self.assertEqual(c.get("/proxy/s/a",headers=h).status_code,503)
  self.assertEqual(c.get("/proxy/s/a",headers=h).status_code,503)
  self.assertEqual(c.get("/operations",headers=h).json()["counters"]["circuit_rejected"],1)
 def test_public_cache_invalidation(self):
  calls=[]
  def handler(r):
   calls.append(r.method);return httpx.Response(200,text="data",headers={"cache-control":"public"})
  c=TestClient(create_app({"s":"http://s.local"},key="k",cache_ttl=60,transport=httpx.MockTransport(handler)))
  h={"x-api-key":"k"}
  c.get("/proxy/s/a",headers=h);self.assertEqual(c.get("/proxy/s/a",headers=h).headers["x-cache"],"HIT")
  c.post("/proxy/s/a",headers=h);c.get("/proxy/s/a",headers=h)
  self.assertEqual(calls,["GET","POST","GET"])
