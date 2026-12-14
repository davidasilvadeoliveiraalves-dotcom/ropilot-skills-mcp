"""Native Roblox Studio MCP transport. Studio manages OAuth and upload directories."""
import os,json,asyncio,re,contextlib
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

def decode(raw):
    try:return json.loads(raw)
    except ValueError:raise RuntimeError(raw[:480]) from None

class Studio:
    def __init__(self,s): self.s=s
    async def call(self,tool,**args):
        async with asyncio.timeout(65):
            r=await self.s.call_tool(tool,args)
        raw="\n".join(c.text for c in r.content if c.type=="text").strip()
        if r.isError or not raw:raise RuntimeError(raw[:640] or 'No response from Studio')
        return raw

    async def resolve(self,place_id):
        rooms=decode(await self.call("list_roblox_studios"))["studios"]
        choices=[r for r in rooms if r.get("placeId")==place_id and r.get("mode")=="Edit"]
        if len(choices)!=1: raise ValueError("Open exactly one instance of the requested place in Studio Edit mode.")
        self.sid=choices[0]["id"]
        await self.call("list_roblox_skills",studio_id=self.sid)
        self.info=decode(await self.call("execute_luau",studio_id=self.sid,datamodel_type="Edit",code='return {kind=game.CreatorType.Name,owner=game.CreatorId,user=game:GetService("StudioService"):GetUserId(),place=game.PlaceId,universe=game.GameId}'))
        if self.info['place']!=place_id:raise ValueError("Studio place changed")
        return self.info

    async def api(self,method,endpoint,scopes,**args):
        raw=await self.call('open_cloud_invoke',studio_id=self.sid,method=method,endpoint=endpoint,scopes=scopes,**args)
        match=re.match(r"^(?:GET|POST) \S+ -> (\d+)[^\n]*\n+(.*)$",raw,re.S)
        if not match:raise RuntimeError(raw[:520])
        if not 200<=int(match[1])<300: raise RuntimeError(raw[:520])
        return decode(match[2])
    async def check(self):
        return await self.api("GET","/cloud/v2/universes/"+str(self.info["universe"]),["asset:read","asset:write"])

@contextlib.asynccontextmanager
async def connect():
    if os.name!="nt":raise RuntimeError("Automatic publication requires Roblox Studio MCP for Windows")
    # Fixed launcher, no shell input derived from a tool argument.
    params=StdioServerParameters(command=str(Path(os.environ['SystemRoot'])/'System32/cmd.exe'),
        args=['/d','/c',r'%LOCALAPPDATA%\Roblox\mcp.bat'])
    error=None
    try:
        async with stdio_client(params) as (a,b),ClientSession(a,b) as s:
            async with asyncio.timeout(22):await s.initialize()
            try: yield Studio(s)
            except Exception as e:error=e
    except ExceptionGroup as eg:
        child=eg
        while isinstance(child,ExceptionGroup):child=child.exceptions[0]
        raise RuntimeError("Studio MCP: "+str(child)[:600]) from None
    if error:raise error

