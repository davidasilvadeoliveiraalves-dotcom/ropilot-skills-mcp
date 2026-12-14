"""Local MCP. Runs fixed Blender jobs in a fresh process, never arbitrary tool-supplied code."""
import json, math, os, re, shutil, subprocess, tempfile, time
from pathlib import Path
from typing import Literal
from mcp.server.fastmcp import FastMCP
from PIL import Image, ImageOps, ImageDraw
import imageio_ffmpeg as ff

app = FastMCP("studio_bridge", log_level="WARNING")
HERE = Path(__file__).resolve().parent
ROOT = Path(os.getenv("STUDIO_BRIDGE_DIR", Path.home()/"StudioBridge")).resolve()
BLENDER = os.getenv("STUDIO_BRIDGE_BLENDER") or shutil.which("blender") or next(
    (str(p) for p in sorted(Path("C:/Program Files/Blender Foundation").glob("Blender */blender.exe"), reverse=True)), "")
HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
Image.MAX_IMAGE_PIXELS = 32000000

def source(name, suffixes):
    if not name or not name.strip() or name.startswith(("\\","//")) or ":" in name[2:]:
        raise ValueError("Invalid local path")
    p = (ROOT/name).resolve(strict=True)
    if not p.is_relative_to(ROOT) or not p.is_file() or p.suffix.lower() not in suffixes.split():
        raise ValueError(f"Expected {suffixes} under {ROOT}")
    return p

def job(prefix):
    ROOT.mkdir(parents=True,exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=prefix+'-', dir=ROOT))

def bounded(v,a,b):
    if not a<=v<=b: raise ValueError(f"Expected {a}..{b}")
    return v

def text(value,n=80):
    if not isinstance(value,str) or not value.strip() or not 0<len(value)<=n or any(ord(c)<32 for c in value):
        raise ValueError("Invalid label")
    return value

def literal(data):
    # JSON escaped as one Luau string, including quotes and control characters.
    return json.dumps(json.dumps(data,ensure_ascii=False,allow_nan=False),ensure_ascii=False)

def snippet(file,data):
    code=(HERE/file).read_text(encoding="utf8")
    return 'local options = game:GetService("HttpService"):JSONDecode('+literal(data)+')\n'+code

@app.tool()
def bridge_status() -> dict:
    """Show local tools and the only permitted input/output directory. No uploads or live editor access."""
    ROOT.mkdir(parents=True,exist_ok=True)
    return dict(directory=str(ROOT),blender=BLENDER,ffmpeg=ff.get_ffmpeg_exe(),transport="stdio",version="2.0")

@app.tool()
def studio_snapshot(path:list[str]) -> str:
    """Return read-only Luau for Roblox Studio execute_luau. Path starts with Workspace, or [] for selection. Captures parts, materials, transforms and Motor6D joints."""
    return snippet("snapshot.luau",[text(p,150) for p in path])

@app.tool()
def ui_builder(name:str,title:str,items:list[str],theme:Literal["clean","simulator"]="clean",install:bool=False) -> str:
    """Generate native Luau menu with scrolling list and toggle. Default builds/destroys detached preview. install=true returns code for Edit mode creating a new ScreenGui only."""
    bounded(len(items),1,100)
    return snippet("ui.luau",dict(name=text(name),title=text(title),items=[text(s) for s in items],theme=theme,install=install))

@app.tool()
def ui_audit(path:list[str]) -> str:
    """Return read-only Luau reporting text fit, clipped elements and small touch targets. Use a live PlayerGui path in Client."""
    if not path: raise ValueError("GUI path required")
    return snippet("audit.luau",[text(p,150) for p in path])

def worker(operation,blend=None,**params):
    if not BLENDER: raise RuntimeError("Blender not found")
    src=None if operation in ("proxy","import") else source(blend,".blend")
    out=job(operation)
    request=out/"job.json"
    request.write_text(json.dumps(dict(op=operation,**params),allow_nan=False),encoding="utf8")
    args=[BLENDER,"--background","--factory-startup","--offline-mode","--disable-autoexec","-t","4"]
    if src: args.append(str(src))
    args+=["--python-exit-code","7","--python",str(HERE/("preview_worker.py" if operation=="preview" else "worker.py")),"--",str(request)]
    with (out/"blender.log").open("wb") as log:
        r=subprocess.run(args,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,cwd=out,timeout=240,creationflags=HIDDEN)
    if r.returncode or not (out/"result.json").exists():
        raise RuntimeError(f"Blender {r.returncode}: "+(out/"blender.log").read_text(errors="replace")[-1000:])
    result=json.loads((out/"result.json").read_text(encoding="utf8"))
    return dict(directory=str(out),**result)

@app.tool()
def studio_to_blend(snapshot:dict) -> dict:
    """Create .blend from studio_snapshot JSON. Blocks, ellipsoids, cylinders, wedges, corner wedges and Motor6D armature. Other geometry uses labeled bounding proxies, not original mesh data."""
    bounded(len(snapshot["parts"]),1,500)
    if not isinstance(snapshot["parts"],list): raise ValueError("Expected a list of Studio parts")
    if len(json.dumps(snapshot,allow_nan=False))>1000000: raise ValueError("Snapshot too large")
    return worker("proxy",snapshot=snapshot)

@app.tool()
def blend_to_studio(blend:str,name:str,collection:str="",frame:int=1,install:bool=False) -> str:
    """Return Luau for a static anchored copy of 1.1 studio_to_blend primitives, using original pivot. No rigs, scripts, textures or uploads. Default preview is detached. install=true prepares creation in Edit."""
    label=text(name)
    data=worker("parts",blend,collection=collection,frame=frame)
    return snippet("parts.luau",dict(parts=data["parts"],pivot=data["pivot"],name=label,install=install))

@app.tool()
def inspect_blend(blend:str,collection:str="",triangle_limit:int=20000,gap:float=0.05) -> dict:
    """Audit evaluated triangles, boundary/nonmanifold edges, materials, UVs, bounds and near gaps between bounding boxes. Trusted local .blend only."""
    return worker("inspect",blend,collection=collection,limit=bounded(triangle_limit,1,10000000),gap=bounded(gap,0,10))

@app.tool()
def export_model(blend:str,collection:str="",format:Literal["glb","fbx"]="glb",rigged:bool=False) -> dict:
    """Export meshes and optionally rig/animation to local GLB or FBX. Empty collection selects all scene meshes. No upload."""
    return worker("export",blend,collection=collection,format=format,rigged=rigged)

@app.tool()
def render_icon(blend:str,collection:str="",pixels:int=512,yaw:float=35,elevation:float=24,frame:int=1) -> dict:
    """Render selected collection on transparent PNG with auto framing, CPU lighting and orthographic camera. Angles in degrees."""
    result=worker("render",blend,collection=collection,pixels=bounded(pixels,64,2048),yaw=bounded(yaw,-360,360),elevation=bounded(elevation,-89,89),frame=frame)
    with Image.open(result["file"]) as image:
        box=image.getchannel("A").getbbox()
        if not box:
            raise ValueError("Blank icon. Check transparency and collection render visibility.")
        result["alpha_bounds"]=box
        result["touches_edge"]=min(box[:2])==0 or max(box[2:])>=pixels
    return result

@app.tool()
def sample_animation(blend:str,start:int,end:int,step:int=1) -> dict:
    """Sample local transform keys of an animated studio_to_blend Motor6D proxy into a JSON clip for animation_sequence."""
    bounded(step,1,120)
    bounded(end-start,1,300*step)
    return worker("sample",blend,start=start,end=end,step=step)

@app.tool()
def animation_sequence(clip:str,name:str,loop:bool=False,install:bool=False) -> str:
    """Convert a sampled clip into Luau for a local KeyframeSequence. Default detached validation. install=true prepares Studio Edit code storing it in ServerStorage. No publication."""
    file=source(clip,".json")
    data=clip_tools.load_clip(file)
    return snippet("clip.luau",dict(clip=data,name=text(name),loop=loop,install=install))

@app.tool()
def vfx_texture(shape:Literal["glow","ring","spark","burst"],pixels:int=256,color:str="#FFFFFF") -> dict:
    """Produce a local transparent radial particle PNG suitable for inspection on dark or light backgrounds."""
    bounded(pixels,32,1024)
    if not re.fullmatch(r"#[0-9a-fA-F]{6}",color): raise ValueError("Expected #RRGGBB")
    im=Image.new("RGBA",(pixels,pixels),color)
    def intensity(i,j):
        x,y=(2*(i+.5)/pixels-1,2*(j+.5)/pixels-1)
        r=math.hypot(x,y)
        if r>=1:return 0
        if shape=="ring": a=math.exp(-((r-.71)/.06)**2)
        elif shape=="spark": a=(1-r)**2*math.exp(-abs(x*y)*110)
        elif shape=="burst": a=(1-r)**2*(.2+.8*abs(math.cos(6*math.atan2(y,x)))**12)
        else:a=(1-r*r)**4
        return round(255*a)
    im.putalpha(Image.frombytes("L",im.size,bytes(intensity(i,j) for j in range(pixels) for i in range(pixels))))
    path=job("particle")/"particle.png"
    im.save(path)
    return {"file":str(path)}

def sheet(paths,columns,tile):
    bounded(len(paths),1,64)
    columns=min(len(paths),bounded(columns,1,8))
    bounded(tile,64,512)
    out=Image.new("RGB",(columns*tile,math.ceil(len(paths)/columns)*tile),(25,29,39))
    for i,p in enumerate(paths):
        with Image.open(p) as f:
            img=ImageOps.contain(ImageOps.exif_transpose(f).convert("RGBA"),(tile-8,tile-24))
        x,y=(i%columns)*tile,(i//columns)*tile
        out.paste(img,(x+(tile-img.width)//2,y+(tile-20-img.height)//2),img)
        ImageDraw.Draw(out).text((x+5,y+tile-17),str(i+1),fill="white")
    path=job("sheet")/"sheet.png"
    out.save(path)
    return str(path)

@app.tool()
def contact_sheet(images:list[str],columns:int=4,tile:int=256) -> dict:
    """Assemble a numbered local sheet of 1–64 PNG, JPEG or WebP files for VFX, UI or render review."""
    bounded(len(images),1,64)
    return dict(file=sheet([source(i,".png .jpg .jpeg .webp") for i in images],columns,tile))

@app.tool()
def video_frames(video:str,times:list[float]) -> dict:
    """Extract up to 16 timestamps in seconds and a contact sheet. Use [] for metadata only. Local files only."""
    file=source(video,".mp4 .mov .webm .mkv .gif")
    bounded(len(times),0,16)
    for t in times: bounded(t,0,86400)
    deadline=time.monotonic()+215
    args=[ff.get_ffmpeg_exe(),"-hide_banner","-nostdin","-protocol_whitelist","file","-format_whitelist","mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,gif"]
    def run(opts):
        remaining=deadline-time.monotonic()
        if remaining<=0: raise TimeoutError("Video took too long. Request fewer frames.")
        r=subprocess.run(args+opts,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,
            timeout=min(35,remaining),creationflags=HIDDEN)
        return r.returncode,r.stderr.decode(errors="replace")
    _,meta=run(["-i",str(file)])
    lines=[s.strip()[:250] for s in meta.splitlines() if "Duration:" in s or "Video:" in s]
    if not any("Video:" in line for line in lines): raise ValueError("No video stream: "+meta[-250:])
    match=re.search(r"Duration: (\d+):(\d+):([\d.]+)",meta)
    duration=None
    if match:
        h,m,s=map(float,match.groups())
        duration=h*3600+m*60+s
        if any(t>=duration for t in times):raise ValueError(f"Time outside video of {duration:g} seconds")
    result=dict(metadata=lines[:5],duration=duration,times=times,images=[],sheet=None)
    if not times:return result
    # Decode from previous keyframe through requested PTS, keeping only the last frame.
    scale="scale=w='min(1280,iw)':h='min(1280,ih)':force_original_aspect_ratio=decrease"
    with tempfile.TemporaryDirectory(dir=ROOT,prefix=".decoding-") as tmp:
        paths=[]
        for i,t in enumerate(times):
            p=Path(tmp)/f"{i:02d}.png"
            seek=["-ss",str(t)]
            opts=["-frames:v","1","-vf",scale]
            if duration is not None:
                seek+=["-noaccurate_seek"]
                opts=["-vf","trim=end_pts=1,"+scale,"-fps_mode","passthrough","-update","1"]
            rc,log=run(["-loglevel","error",*seek,"-i",str(file),"-map","0:v:0",*opts,"-n",str(p)])
            if rc or not p.is_file(): raise ValueError(f"Cannot decode {t}s: "+log[-240:])
            paths.append(p)
        preview=sheet(paths,4,256)
        out=job("frames")
        result.update(images=[str(p.replace(out/p.name)) for p in paths],sheet=preview)
    return result

import mesh_tools,clip_tools,preview_tools,publish_tools
publish_tools.register(app,source,ROOT)
clip_tools.register(app,source,worker,job)
preview_tools.register(app,source,worker,job)
mesh_tools.register(app,source,worker,job)

if __name__=="__main__":
    app.run(transport="stdio")

