import asyncio
import httpx

async def request_upstream(client,method,url,params,body,headers,retries=1):
    # Retry only GET; writes must not be duplicated.
    attempts=1+retries if method=="GET" else 1
    for attempt in range(attempts):
        try:
            response=await client.request(method,url,params=params,content=body,headers=headers)
            if response.status_code not in (502,503,504) or attempt==attempts-1:return response
        except (httpx.ConnectError,httpx.TimeoutException):
            if attempt==attempts-1:raise
        await asyncio.sleep(.05*(2**attempt))

async def check_services(routes,transport=None):
    async with httpx.AsyncClient(timeout=2,transport=transport,follow_redirects=False,trust_env=False) as client:
        async def check(name,url):
            try:
                response=await client.get(url.rstrip("/")+"/health")
                return name,{"healthy":200<=response.status_code<300,"status":response.status_code}
            except httpx.HTTPError:return name,{"healthy":False,"status":None}
        return dict(await asyncio.gather(*(check(n,u) for n,u in routes.items())))
