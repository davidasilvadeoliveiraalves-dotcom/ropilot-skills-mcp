"""Offline regression checks. Never connects to Studio or sends an asset."""
import asyncio,contextlib,json,tempfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import publish_tools as api
from mcp.server.fastmcp import FastMCP

class MockStudio:
    sid='mock'
    sends=0
    owner=42
    inserts=0
    fail=False
    async def resolve(self,p):return dict(kind='User',owner=self.owner,user=42)
    async def check(self):pass
    async def api(self,verb,endpoint,scopes,**kw):
        if verb=='POST':
            self.sends+=1
            if self.fail:raise TimeoutError("unknown result")
            assert json.loads(kw['body'])['request']['creationContext']['expectedPrice']==0
            return {'operationId':'demo'}
        state='Reviewing' if 'operations' in endpoint else 'Approved'
        data={'assetId':'123','moderationResult':{'moderationState':state}}
        return dict(done=True,response=data) if state=='Reviewing' else data
    async def call(self,tool,**kw):
        if tool=='insert_asset':
            self.inserts+=1
            return json.dumps({'status':'success','assetId':'123','tag':'Assistant:1234'})
        if 'return result' in kw['code']:return '{"class":"Decal"}'
        return 'false'
async def main():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        fake=MockStudio()
        @contextlib.asynccontextmanager
        async def connect():yield fake
        app=FastMCP('test')
        api.register(app,lambda path,ext:root/path,root)
        async def call(tool,**kw):
            return await app._tool_manager.call_tool('asset_'+tool,kw)
        async def bad(tool,**kw):
            try:await call(tool,**kw)
            except Exception:return
            raise AssertionError(tool)
        file=root/'test.png'
        Image.new('RGB',(4,4),'red').save(file)
        with patch.object(api,'connect',connect),patch.object(api.asyncio,'sleep',new=instant):
            args=dict(file='test.png',name='Icon',place_id=1,creator_type='User',creator_id=42)
            p=await call('plan',**args)
            args['plan_id']=p['plan_id']
            await bad('publish',**args)
            fake.owner=7
            await bad('publish',**args,confirmed=True)
            fake.owner=42
            await bad('publish',**dict(args,name='changed'),confirmed=True)
            assert fake.sends==0
            r=await call('publish',**args,confirmed=True)
            assert r['state']=='approved'
            assert (await call('publish',**args,confirmed=True))==r and fake.sends==1
            k=dict(receipt=p['receipt'])
            assert (await call('status',**k))['uri']=='rbxassetid://123'
            await bad('insert',**k)
            for i in range(2):
                assert (await call('insert',**k,confirmed=True))['state']=='inserted'
            assert fake.inserts==1
            Image.new('RGB',(4,4),'blue').save(file)
            await bad('publish',**args,confirmed=True)
            p=await call('plan',**{k:v for k,v in args.items() if k!='plan_id'})
            args.update(plan_id=p['plan_id'])
            fake.fail=True
            for i in range(2):
                assert (await call('publish',**args,confirmed=True))['state']=='uncertain'
            assert fake.sends==2
    print('PASS consent, identity, hash, polling, moderation, receipt, insertion and timeout deduplication')
async def instant(seconds):pass
if __name__=='__main__':asyncio.run(main())
