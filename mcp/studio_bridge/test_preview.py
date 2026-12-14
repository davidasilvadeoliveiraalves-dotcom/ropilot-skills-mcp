"""Offline regression tests. Uses isolated Blender processes, never connects to Studio."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from preview_tools import register

HERE = Path(__file__).resolve().parent


class TestApp:
    def tool(self):
        def decorate(fn):
            self.preview = fn
            return fn
        return decorate


def main():
    blender = os.getenv("STUDIO_BRIDGE_BLENDER") or shutil.which("blender") or next(
        (str(p) for p in sorted(Path("C:/Program Files/Blender Foundation").glob("Blender */blender.exe"), reverse=True)), "")
    assert blender, "Set STUDIO_BRIDGE_BLENDER"
    with tempfile.TemporaryDirectory(prefix="studio-mesh-test-") as temp:
        root = Path(temp)
        saved = root / "check.blend"
        def run(*args):
            proc = subprocess.run([blender, "--background", "--factory-startup", "--offline-mode", "--disable-autoexec",
                "-t","3","--python-exit-code","7",*args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, cwd=root, timeout=120, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            if proc.returncode:
                raise RuntimeError(proc.stdout.decode(errors="replace")[-1300:])
        script = """import bpy
def coll(name,obj):
    c=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    c.objects.link(obj)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=2)
cube=bpy.context.object
cube.name='bad name ]=] print(123)'
cube.scale.x=-1
paint=cube.data.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='CORNER')
for item in paint.data:item.color=(1,0,.25,1)
coll('Cube',cube)
bpy.ops.mesh.primitive_torus_add(major_segments=12,minor_segments=6)
torus=bpy.context.object
torus.location.x=4
coll('Torus',torus)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5)
coll('TooLarge',bpy.context.object)
bpy.ops.wm.save_as_mainfile(filepath=%r)
""" % str(saved)
        run("--python-expr", script)

        def source(name, ext):
            assert Path(name)==saved and saved.suffix==ext
            return saved
        def worker(op, blend, **kw):
            assert op=="preview" and blend==str(saved)
            req=root/"job.json"
            req.write_text(json.dumps(dict(op=op,**kw)),encoding="utf8")
            run(str(saved),"--python",str(HERE/"preview_worker.py"),"--",str(req))
            return json.loads((root/"result.json").read_text(encoding="utf8"))

        app=TestApp()
        register(app,source,worker,None)
        def preview(name):
            code=app.preview(str(saved),name)
            assert 'bad name' not in code and "workspace" not in code.lower()
            return json.loads(json.loads(code.splitlines()[0].split('JSONDecode(')[1][:-1]))
        cube=preview('Cube')
        assert len(cube['v'])==8 and len(cube['f'])==12 and len(cube['n'])==6
        assert cube['c']==[[255,0,137,255]],cube['c']
        assert all(0 not in (f[2],f[6],f[10]) for f in cube['f'])
        for f in cube['f']:
            a,b,c=(cube['v'][f[i]-1] for i in (0,4,8))
            normal=cube['n'][f[1]-1]
            ab=[y-x for x,y in zip(a,b)]
            ac=[y-x for x,y in zip(a,c)]
            product=sum(normal[i]*(ab[(i+1)%3]*ac[(i+2)%3]-ab[(i+2)%3]*ac[(i+1)%3]) for i in range(3))
            assert product>0,"Winding after mirrored scale"
        torus=preview("Torus")
        assert len(torus["f"])==144 and len(torus["v"])==72 and len(torus["u"])>72
        try:
            preview("TooLarge")
        except RuntimeError as e:
            assert "budget exceeded" in str(e),str(e)
        else:
            raise AssertionError("Missing mesh budget guard")
        print("PASS preview geometry, UV seams, mirrored winding, normals, colors, budget")


if __name__=="__main__":
    main()
