import os, time, secrets, asyncio
from collections import defaultdict, deque
from urllib.parse import urlsplit
import httpx
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import Response

def create_app(routes=None, key=None, rate=30, transport=None, cache_ttl=0, failure_threshold=3, retries=0):
    app = FastAPI(title="Service Routing Gateway")
    routes = routes or {"catalog": os.getenv("CATALOG_URL","http://127.0.0.1:8001"),
                        "orders": os.getenv("ORDERS_URL","http://127.0.0.1:8002")}
    key = key or os.getenv("GATEWAY_KEY") or secrets.token_urlsafe(32)
    for url in routes.values():
        parsed=urlsplit(url)
        if parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Invalid upstream URL")
    from telemetry import TrafficTelemetry
    from upstream import request_upstream,check_services
    telemetry=TrafficTelemetry()
    from resilience import Resilience
    resilience=Resilience(threshold=failure_threshold,cache_ttl=cache_ttl)
    buckets=defaultdict(deque); counts=defaultdict(int); lock=asyncio.Lock()
    @app.get("/health")
    async def health(): return {"status":"ok","services":list(routes)}
    @app.get("/metrics")
    async def metrics(request:Request):
        if not secrets.compare_digest(request.headers.get("x-api-key",""),key): raise HTTPException(401,"Invalid API key")
        async with lock: return dict(counts)
    @app.get("/operations")
    async def operations(request:Request):
        if not secrets.compare_digest(request.headers.get("x-api-key",""),key):raise HTTPException(401,"Invalid API key")
        async with lock:return resilience.report()
    @app.get("/operations/traffic")
    async def traffic(request:Request):
        if not secrets.compare_digest(request.headers.get("x-api-key",""),key):raise HTTPException(401,"Invalid API key")
        return telemetry.summary()
    @app.get("/operations/upstreams")
    async def upstream_health(request:Request):
        if not secrets.compare_digest(request.headers.get("x-api-key",""),key):raise HTTPException(401,"Invalid API key")
        return await check_services(routes,transport)
    @app.api_route("/proxy/{service}/{path:path}",methods=["GET","POST","PUT","PATCH","DELETE"])
    async def proxy(service:str,path:str,request:Request):
        if not secrets.compare_digest(request.headers.get("x-api-key",""),key): raise HTTPException(401,"Invalid API key")
        if service not in routes: raise HTTPException(404,"Unknown service")
        if any(part in (".","..") for part in path.split("/")) or "\\" in path: raise HTTPException(400,"Invalid path")
        client=request.client.host if request.client else "unknown"
        async with lock:
            bucket=buckets[client]; now=time.monotonic()
            while bucket and bucket[0]<=now-60: bucket.popleft()
            if len(bucket)>=rate: counts["limited"]+=1; raise HTTPException(429,"Rate limit exceeded")
            bucket.append(now); counts["requests"]+=1
        data=bytearray()
        async for chunk in request.stream():
            data.extend(chunk)
            if len(data)>1024*1024: raise HTTPException(413,"Request too large")
        body=bytes(data)
        started=time.perf_counter()
        rid=secrets.token_hex(12)
        headers={"x-request-id":rid}
        if request.headers.get("content-type"): headers["content-type"]=request.headers["content-type"]
        cachekey=(service,path,tuple(request.query_params.multi_items()))
        async with lock:
            if cache_ttl and request.method=="GET":
                cached=resilience.get(cachekey)
                if cached is not None:
                    content,status,media=cached
                    telemetry.record(service,request.method,status,time.perf_counter()-started)
                    return Response(content,status_code=status,media_type=media,headers={"x-request-id":rid,"x-cache":"HIT"})
            if not resilience.admit(service):raise HTTPException(503,"Upstream circuit open")
        try:
            async with httpx.AsyncClient(timeout=5,transport=transport,follow_redirects=False,trust_env=False) as http:
                result=await request_upstream(http,request.method,routes[service].rstrip("/")+"/"+path,list(request.query_params.multi_items()),body,headers,max(0,min(retries,2)))
        except httpx.TimeoutException:
            async with lock:resilience.record(service,False)
            telemetry.record(service,request.method,504,time.perf_counter()-started)
            raise HTTPException(504,"Upstream timed out")
        except httpx.HTTPError:
            async with lock:resilience.record(service,False)
            telemetry.record(service,request.method,502,time.perf_counter()-started)
            raise HTTPException(502,"Upstream unavailable")
        async with lock:
            counts[f"status_{result.status_code}"]+=1
            resilience.record(service,result.status_code<500)
            if request.method!="GET":resilience.invalidate(service)
            if cache_ttl and request.method=="GET" and result.status_code==200 and len(result.content)<=262144 and "public" in result.headers.get("cache-control","").lower() and not result.headers.get("vary") and not result.headers.get("set-cookie"):
                resilience.put(cachekey,(result.content,result.status_code,result.headers.get("content-type")))
        telemetry.record(service,request.method,result.status_code,time.perf_counter()-started)
        return Response(result.content,status_code=result.status_code,media_type=result.headers.get("content-type"),headers={"x-request-id":rid})
    return app

app=create_app(cache_ttl=int(os.getenv("PUBLIC_CACHE_TTL","0")),retries=int(os.getenv("GATEWAY_RETRIES","1")))
