import asyncio, sys, tempfile, os, json, subprocess, math, struct
from pathlib import Path
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

here=Path(__file__).resolve().parent
server=Path(sys.argv[1]) if len(sys.argv)>1 else here/"server.py"
out=Path(tempfile.mkdtemp(prefix="bridge-qa-",dir=Path.cwd()))
print("RUN",out,flush=True)
fixture=json.loads((here/"fixture.json").read_text())
async def main():
    params=StdioServerParameters(command=sys.executable,args=["-B",str(server)],env={**os.environ,"STUDIO_BRIDGE_DIR":str(out)})
    async with stdio_client(params) as (read,write),ClientSession(read,write) as s:
        init=await s.initialize()
        tools={t.name for t in (await s.list_tools()).tools}
        print(init.serverInfo.name,len(tools),flush=True)
        used=set()
        async def call(tool,fail=False,**kw):
            result=await s.call_tool(tool,kw)
            val=result.content[0].text
            assert bool(result.isError)==fail,(tool,val[:1200])
            if fail: print('rejected',tool,flush=True);return
            used.add(tool)
            print('OK',tool,flush=True)
            if val.startswith('{'): return json.loads(val)
            return val
        status=await call('bridge_status')
        assert Path(status["directory"])==out
        path=["Workspace","Example"]
        for tool,kw in [('studio_snapshot',dict(path=path)),('ui_audit',dict(path=['StarterGui']))]:
            (out/(tool+'.lua')).write_text(await call(tool,**kw),encoding='utf8')
        for theme in ['clean','simulator']:
            for install in [True,False]:
                code=await call('ui_builder',name="BridgeQA",title='Loja "Especial" 🎈',items=["Teste A","Teste B"],theme=theme,install=install)
                (out/(theme+str(install)+'.lua')).write_text(code,encoding='utf8')
        await call("ui_builder",True,name="x",title="t",items=[])
        await call("inspect_blend",True,blend=str(server))
        await call("inspect_blend",True,blend="")
        await call("contact_sheet",True,images=['../server.py'])
        await call('vfx_texture',True,shape='spark',pixels=4096)
        images=[]
        for shape in ['ring','glow','burst','spark']:
            f=(await call("vfx_texture",shape=shape,color="#7AFAFF"))['file']
            im=Image.open(f)
            assert im.mode=='RGBA' and im.getchannel('A').getextrema()[0]==0 and im.getchannel('A').getextrema()[1]>200
            images.append(f)
        grid=(await call("contact_sheet",images=images,columns=2))['file']
        assert Image.open(grid).size==(512,512)
        video=out/"test.mp4"
        subprocess.run([status['ffmpeg'],'-loglevel','error','-f','lavfi','-i','testsrc2=size=160x120:rate=10:duration=1','-c:v','libx264',str(video)],check=True)
        before=set(out.iterdir())
        assert not (await call('video_frames',video=str(video),times=[]))['images']
        await call('video_frames',True,video=str(video),times=[0,1.1])
        assert set(out.iterdir())==before
        gif=out/'qa.gif'
        frames=[Image.new("RGB",(80,60),rgb) for rgb in ["red","green","blue","white"]]
        frames[0].save(gif,save_all=True,append_images=frames[1:],duration=250,loop=0)
        gif_shots=await call("video_frames",video=str(gif),times=[.1,.25,.60,.94])
        for ref,f in zip(frames,gif_shots['images']):
            with Image.open(f) as im:
                assert im.size==ref.size and im.convert("RGB").getpixel((3,3))==ref.getpixel((3,3)),f
        shots=await call('video_frames',video=str(video),times=[0,.4,.8])
        assert len(set(Path(p).read_bytes() for p in shots['images']))==3
        assert Image.open(shots["images"][0]).size==(160,120)
        proxy=await call("studio_to_blend",snapshot=fixture)
        assert proxy['parts']==3 and proxy['joints']==2 and not proxy['bounding_proxies']
        blend=proxy["file"]
        code=await call("blend_to_studio",blend=blend,name="BridgeQAStatic")
        (out/"static.lua").write_text(code,encoding="utf8")
        manifest=json.loads(json.loads(code.split("JSONDecode(",1)[1].splitlines()[0][:-1]))
        assert len(manifest["parts"])==3
        for src in fixture["parts"]:
            dst=next(p for p in manifest["parts"] if p["name"]==src["name"])
            assert dst["shape"]==src["shape"]
            for key in ["cf","size","color"]:
                assert all(abs(a-b)<.0001 for a,b in zip(src[key],dst[key])),(key,dst)
        report=await call("inspect_blend",blend=blend,collection="StudioParts",triangle_limit=50)
        print('audit',report['near_gaps'],report['nonmanifold'],report['triangles'],report['over_limit'],flush=True)
        assert report['near_gaps']==1 and report['nonmanifold']==0 and report['over_limit']==2
        icon=await call("render_icon",blend=blend,pixels=256)
        alpha=Image.open(icon['file']).getchannel('A')
        box=alpha.getbbox()
        assert box and min(box[:2])>0 and max(box[2:])<256
        assert icon['alpha_bounds']==list(box) and not icon['touches_edge']
        for fmt in ['glb','fbx']:
            artifact=await call("export_model",blend=blend,format=fmt)
            data=Path(artifact['file']).read_bytes()
            if fmt=='glb':
                assert data[:4]==b'glTF'
                gltf=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
                assert len(gltf["meshes"])==3
            else:assert data.startswith(b'Kaydara FBX')
        script="""import bpy,math
rig=bpy.data.objects['StudioRig']
b=rig.pose.bones['Arm']
b.rotation_mode='XYZ'
for f,v in [(1,0),(13,math.pi/2),(25,0)]:
    b.rotation_euler.z=v
    b.keyframe_insert(data_path='rotation_euler',frame=f)
bpy.context.scene.frame_end=25
col=bpy.data.collections.new('ArmOnly')
bpy.context.scene.collection.children.link(col)
col.objects.link(bpy.data.objects['Arm'])
bpy.ops.wm.save_as_mainfile(filepath=%r)
for frame,x in [(1,0),(25,3)]:
    rig.location.x=x
    rig.keyframe_insert(data_path='location',frame=frame)
bpy.data.collections['StudioParts'].hide_render=True
col.hide_render=True
bpy.data.objects['Base'].data.vertices[0].co.x-=.2
bpy.context.view_layer.objects.active=bpy.data.objects['Arm']
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.wm.save_as_mainfile(filepath=%r)
""" % (str(out/'action.blend'),str(out/'moving.blend'))
        subprocess.run([status['blender'],'--background','--factory-startup','--disable-autoexec',blend,'--python-exit-code','7','--python-expr',script],stdout=subprocess.DEVNULL,check=True,timeout=90)
        animated=str(out/'action.blend')
        await call("export_model",blend=animated,format="fbx",rigged=True)
        glb=await call("export_model",blend=animated,collection="ArmOnly",format="glb",rigged=True)
        buf=Path(glb["file"]).read_bytes()
        doc=json.loads(buf[20:20+struct.unpack_from('<I',buf,12)[0]])
        assert glb['armatures']==["StudioRig"] and doc.get('animations') and doc.get('skins') and any("mesh" not in n and n.get("name")=="Arm" for n in doc["nodes"])
        moving=str(out/'moving.blend')
        await call('export_model',blend=moving)
        await call('sample_animation',True,blend=moving,start=1,end=25,step=12)
        await call('render_icon',True,blend=moving,pixels=64)
        await call('blend_to_studio',True,blend=moving,name="Changed")
        clip=await call('sample_animation',blend=animated,start=1,end=25,step=12)
        assert clip['frames']==3 and clip['bones']==2 and clip['duration']==1
        values=json.loads(Path(clip['file']).read_text())
        assert abs(values['frames'][1][1]['Arm'][5]-.707107)<.001
        for flag in [True,False]:
            code=await call('animation_sequence',clip=clip['file'],name='BridgeQAClip',loop=True,install=flag)
            (out/('clip'+str(flag)+'.lua')).write_text(code,encoding='utf8')
        values['frames'][1][0]=0
        (out/'bad.json').write_text(json.dumps(values))
        await call('animation_sequence',True,clip='bad.json',name='Invalid')
        for first in [False,.125]:
            values["frames"][0][0]=first
            values["frames"][1][0]=.5
            (out/'bad.json').write_text(json.dumps(values))
            await call('animation_sequence',True,clip='bad.json',name='Invalid')
        shapes=json.loads(json.dumps(fixture))
        shapes['joints']=[]
        shapes['parts'][0]['shape']='WedgePart'
        shapes['parts'][1]['shape']='CornerWedgePart'
        shapes['parts'][2]['shape']='MeshPart'
        shapes['skippedJoints']=2
        wedges=await call('studio_to_blend',snapshot=shapes)
        assert wedges["bounding_proxies"]==["Tip"] and wedges["skipped_joints"]==2
        report=await call('inspect_blend',blend=wedges['file'])
        assert report['nonmanifold']==0 and report['triangles']==26,report
        await call("export_model",True,blend=wedges['file'],rigged=True)
        await call("blend_to_studio",True,blend=wedges['file'],name="Proxy")
        shapes["parts"].pop()
        wedges_only=await call("studio_to_blend",snapshot=shapes)
        code=await call("blend_to_studio",blend=wedges_only["file"],name="BridgeQAWedges")
        (out/"wedges.lua").write_text(code,encoding="utf8")
        assert all(shape in code for shape in ["WedgePart","CornerWedgePart"])
        assert len(used)==14 and used<=tools
        assert {"import_model","mesh_preview","animation_export"}<=tools
        print("PASS",len(used),"legacy tools",flush=True)
asyncio.run(main())
