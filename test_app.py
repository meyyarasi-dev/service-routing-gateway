import unittest,httpx
from fastapi.testclient import TestClient
from app import create_app
class GatewayTests(unittest.TestCase):
 def setUp(self):
  self.client=TestClient(create_app({"catalog":"http://service.local"},key="test",rate=2,transport=httpx.MockTransport(lambda r:httpx.Response(200,json={"path":r.url.path}))))
 def test_auth_and_routing(self):
  self.assertEqual(self.client.get("/proxy/catalog/items").status_code,401)
  self.assertEqual(self.client.get("/proxy/catalog/items",headers={"x-api-key":"test"}).json(),{"path":"/items"})
 def test_limit(self):
  for _ in range(2): self.assertEqual(self.client.get("/proxy/catalog/items",headers={"x-api-key":"test"}).status_code,200)
  self.assertEqual(self.client.get("/proxy/catalog/items",headers={"x-api-key":"test"}).status_code,429)
