"""Publish through Roblox's installed Studio MCP. Never stores credentials."""
import math,asyncio,hashlib,json,os,re,time
from typing import Literal
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image
from mesh_tools import _read_model,gltf_report,require
from studio_client import connect

TYPES={'.glb':('Model','model/gltf-binary'),'.fbx':('Model','model/fbx'),
       '.png':('Image','image/png'),'.jpeg':('Image','image/jpeg'),'.jpg':('Image','image/jpeg'),
       '.rbxmx':('Animation','model/x-rbxm'),'.rbxm':('Animation','model/x-rbxm')}
def digest(b):return hashlib.sha256(b).hexdigest()
def positive(x):
    require(re.fullmatch(r'[1-9]\d{0,18}',str(x)),'Expected a positive numeric ID')
    return str(x)
def key(x):
    require(isinstance(x,str) and re.fullmatch('[a-f0-9]{64}',x),'Invalid receipt ID')
    return x
def inspect_file(p):
    require(0<p.stat().st_size<=20_000_000,'Use an asset under 20 MB')
    suffix=p.suffix.lower()
    category,mime=TYPES[suffix]
    summary={}
    if suffix=='.glb':
        doc,bin_data=_read_model(p)
        require(bin_data and not any('uri' in x for x in doc.get('buffers',[])+doc.get('images',[])),'Embed model resources')
        summary=gltf_report(doc)
        require(summary['triangles'] and not summary['other_primitives'],'Expected triangulated GLB')
        for m in doc['meshes']:
            require(gltf_report(dict(meshes=[m],accessors=doc['accessors']))['triangles']<=20000,'Split each mesh to at most 20,000 triangles')
    elif category=='Image':
        with Image.open(p) as im:
            require(im.format==('PNG' if suffix=='.png' else 'JPEG') and max(im.size)<8000,'Invalid image format or resolution')
            summary={'width':im.width,'height':im.height}
            im.verify()
    elif suffix=='.rbxmx':
        raw=p.read_bytes()
        require(b'<!' not in raw,'Use plain animation XML')
        doc=ET.fromstring(raw)
        require(doc.tag=='roblox' and len(doc.findall('Item'))==1 and doc.find('Item').get('class')=='KeyframeSequence','Expected one KeyframeSequence')
        require(all(x.get('class') in ('KeyframeSequence','Keyframe','Pose','KeyframeMarker') for x in doc.iter('Item')),'Unexpected animation contents')
        summary={'frames':len(doc.findall('./Item/Item[@class="Keyframe"]')),'verify_in_studio':True}
        require(summary['frames']>=2,'Animation needs at least 2 keys')
    else:
        with p.open('rb') as f:head=f.read(64)
        require(head.startswith(b'<roblox!' if suffix=='.rbxm' else b'Kaydara FBX Binary'),'Expected binary file')
        summary={'verify_in_studio':True}
    return category,mime,summary

def plan(source,file,name,place_id,creator_type,creator_id):
    positive(place_id); positive(creator_id)
    require(creator_type in ('User','Group'),'Invalid creator')
    require(name.strip() and len(name)<=50 and name.isprintable(),'Use a short printable display name')
    p=source(file,' '.join(TYPES))
    kind,mime,stats=inspect_file(p)
    sha=digest(p.read_bytes())
    record=dict(file=str(p),name=name,asset_type=kind,mime=mime,place_id=place_id,creator_type=creator_type,creator_id=creator_id,sha256=sha)
    return dict(**record,summary=stats,bytes=p.stat().st_size,plan_id=digest(json.dumps(record,sort_keys=True).encode()),
        receipt=digest(f'{creator_type}:{creator_id}:{kind}:{sha}'.encode()))

def save(path,data):
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=path.parent,delete=False) as f:
        json.dump(data,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
    os.replace(f.name,path)
def read(path):
    return json.loads(path.read_text(encoding='utf8'))

async def verify(s,p):
    info=await s.resolve(p['place_id'])
    require(info['kind']==p['creator_type'] and info['owner']==p['creator_id'],'Unexpected place owner')
    if info['kind']=='User': require(info['user']==info['owner'],'Studio user differs from target creator')
    return info

def update(rec,obj):
    if obj.get('error'):
        rec.update(state='failed',reason=str(obj['error'])[:380]);return
    if obj.get('operationId'):rec.update(operation=str(obj['operationId']),state='processing')
    asset=obj.get('response') or obj
    if asset.get('assetId'):
        aid=positive(asset['assetId'])
        require(not rec.get('asset_id') or aid==rec['asset_id'],'Asset mismatch')
        state=(asset.get('moderationResult') or {}).get('moderationState','Unknown')
        rec.update(asset_id=aid,uri='rbxassetid://'+aid,moderation=state,
            state={'approved':'approved','rejected':'rejected'}.get(str(state).lower(),'pending'))
    elif obj.get('done'):rec.update(state='failed',reason='No asset ID returned')

async def poll(s,rec,path,wait):
    end=time.monotonic()+min(max(wait,0),75)
    while rec['state'] in ('processing','pending'):
        if rec['state']=='processing':
            op=rec['operation']
            require(re.fullmatch(r'[\w.-]+',op),'Unexpected operation ID')
            endpoint='/assets/v1/operations/'+op
        else:endpoint='/assets/v1/assets/'+positive(rec['asset_id'])
        obj=await s.api('GET',endpoint,['asset:read'])
        update(rec,obj);save(path,rec)
        delay=3 if rec['state']=='processing' else 12
        if rec['state'] not in ('processing','pending') or time.monotonic()+delay>end:break
        await asyncio.sleep(delay)
    return rec

def register(app,source,root):
    folder=root/'.bridge-receipts'
    def receipt_path(value):
        folder.mkdir(parents=True,exist_ok=True)
        require(folder.resolve().is_relative_to(root),'Invalid journal directory')
        return folder/(key(value)+'.json')

    @app.tool()
    def asset_plan(file:str,name:str,place_id:int,creator_type:Literal['User','Group'],creator_id:int)->dict:
        """Offline preflight. GLB/FBX model, PNG/JPEG image or RBXM/RBXMX animation. Confirm owner and permanent upload with the user before asset_publish."""
        p=plan(source,file,name,place_id,creator_type,creator_id)
        path=receipt_path(p['receipt'])
        return dict(**p,previous=read(path) if path.exists() else None)

    @app.tool()
    async def asset_publish(file:str,name:str,place_id:int,creator_type:Literal['User','Group'],creator_id:int,plan_id:str,confirmed:bool=False)->dict:
        """Permanent upload after explicit user consent only. Repeat the exact approved asset_plan parameters and plan_id. Never publishes the game. Deduplicated per owner and file content."""
        require(confirmed,'Obtain explicit permission for this permanent asset first')
        p=plan(source,file,name,place_id,creator_type,creator_id)
        require(p['plan_id']==key(plan_id),'File or destination changed. Run asset_plan again.')
        path=receipt_path(p['receipt'])
        if path.exists():return read(path)
        async with connect() as s:
            await verify(s,p)
            await s.check()
            creator={'userId' if creator_type=='User' else 'groupId':positive(creator_id)}
            body={'request':dict(assetType=p['asset_type'],displayName=name,description="Studio Bridge",
                creationContext=dict(creator=creator,expectedPrice=0))}
            require(digest(Path(p['file']).read_bytes())==p['sha256'],'File changed during preflight')
            rec=dict(p,state='submitting',created=int(time.time()))
            try:
                with path.open('x',encoding='utf8') as f:json.dump(rec,f)
            except FileExistsError: return read(path)
            try:
                obj=await s.api('POST','/assets/v1/assets',['asset:read','asset:write'],
                    body=json.dumps(body),files=[dict(name='fileContent',path=p['file'],contentType=p['mime'])])
                update(rec,obj)
                if rec['state']=='submitting':rec.update(state='uncertain',reason='No operation ID. Check Creator Dashboard before another attempt.')
            except Exception as ex:
                msg=str(ex)[:520]
                rec.update(state='uncertain',reason=msg)
                if 'approved for uploads' in msg or 'approved upload' in msg or 'not in an approved' in msg:
                    rec['state']='folder_blocked'
            if rec['state']=='folder_blocked':
                # No request left the Studio client. Allow an explicit retry after folder approval.
                save(path.with_suffix(".blocked"),rec)
                path.unlink()
                return rec
            save(path,rec)
            return await poll(s,rec,path,35)

    @app.tool()
    async def asset_status(receipt:str,wait_seconds:int=0)->dict:
        """Read a local receipt. Poll pending operations or moderation for up to 75s. Never resubmits a file."""
        path=receipt_path(receipt)
        rec=read(path)
        if rec['state'] not in ('processing','pending'):return rec
        async with connect() as s:
            await verify(s,rec)
            return await poll(s,rec,path,wait_seconds)

    @app.tool()
    async def asset_insert(receipt:str,confirmed:bool=False,position:list[float]|None=None)->dict:
        """Insert an approved asset in the original Studio Edit place once, only when requested. Models go to Workspace, images/animations to ReplicatedStorage. Optional position [x,y,z] places bottom center of a model. Does not save or publish the game."""
        require(confirmed,'Confirm requested insertion')
        path=receipt_path(receipt)
        rec=read(path)
        require(rec['state']=='approved','Wait for asset approval')
        target='game.Workspace' if rec['asset_type']=='Model' else 'game.ReplicatedStorage'
        marker=path.with_suffix('.insert')
        if position is not None:
            require(rec['asset_type']=='Model' and len(position)==3 and all(math.isfinite(x) and abs(x)<=100000 for x in position),'Expected model bottom center [x,y,z]')
        if marker.exists():return read(marker)
        async with connect() as s:
            await verify(s,rec)
            code='return game:GetService("'+target.split('.')[1]+'"):FindFirstChild("Bridge_'+key(receipt)[:16]+'")~=nil'
            name='Bridge_'+receipt[:16]
            exists=await s.call('execute_luau',studio_id=s.sid,datamodel_type='Edit',code=code)
            require(exists.lower()=='false','Target name already exists or could not be checked')
            status=dict(state='inserting',target=target,name=name,asset_id=positive(rec['asset_id']))
            with marker.open('x') as f:json.dump(status,f)
            result=await s.call("insert_asset",studio_id=s.sid,assetId=status['asset_id'],assetName=name,assetType=rec['asset_type'],parentPath=target)
            status.update(state='verify',studio_result=result[:1500])
            save(marker,status)
            parsed=json.loads(result)
            require(parsed.get("status")=="success" and str(parsed.get("assetId"))==status['asset_id'],'Inspect Studio insertion result')
            tag=parsed.get("tag","")
            require(re.fullmatch(r"Assistant:[0-9a-fA-F-]+",tag),'Check inserted instance in Studio')
            check=placement_code(name,tag,target,position)
            info=json.loads(await s.call('execute_luau',studio_id=s.sid,datamodel_type='Edit',code=check))
            status.update(state='inserted',verification=info)
            save(marker,status)
            return status

def placement_code(name,tag,target,position):
    return f"""
local item=assert({target}:FindFirstChild("{name}"),"Inserted instance not found")
assert(item:HasTag("{tag}"),"Check insertion tag")
local result={{path=item:GetFullName(),class=item.ClassName}}
if item:IsA("Model") then
    local cf,size=item:GetBoundingBox()
    local desired={("Vector3.new("+",".join(str(x) for x in position)+")") if position else "nil"}
    if desired then
        local shift=desired+Vector3.new(0,size.Y/2,0)-cf.Position
        item:PivotTo(item:GetPivot()+shift)
        cf,size=item:GetBoundingBox()
    end
    local count,textured=0,0
    for _,part in item:GetDescendants() do
        if part:IsA("MeshPart") then
            count+=1
            if part.TextureID~="" or part:FindFirstChildWhichIsA("SurfaceAppearance") then textured+=1 end
        end
    end
    result.meshes=count
    result.textured=textured
    result.center={{cf.X,cf.Y,cf.Z}}
    result.size={{size.X,size.Y,size.Z}}
end
return result"""

