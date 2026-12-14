"""Integration check for a textured and animated skinned model. No external assets required."""
import asyncio
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile

from PIL import Image
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def fixture(root):
    # Non-planar indexed surface with a UV texture, vertex colors and one animated skin.
    doc = {"asset": {"version": "2.0"}, "bufferViews": [], "accessors": []}
    blob = bytearray()

    def accessor(rows, fmt, kind, limits=False):
        while len(blob) % 4:
            blob.append(0)
        start = len(blob)
        for row in rows:
            blob.extend(struct.pack("<" + fmt, *row))
        i = len(doc["accessors"])
        doc["bufferViews"].append({"buffer": 0, "byteOffset": start, "byteLength": len(blob)-start})
        spec = {"bufferView": i, "componentType": 5126 if "f" in fmt else 5123, "count": len(rows), "type": kind}
        if limits:
            spec.update(min=list(map(min, zip(*rows))), max=list(map(max, zip(*rows))))
        doc["accessors"].append(spec)
        return i

    uv = [(x/16, y/16) for y in range(17) for x in range(17)]
    pos = [(u, v, .1 * math.sin(u * 6) * math.cos(v * 4)) for u, v in uv]
    attrs = {
        "POSITION": accessor(pos, "3f", "VEC3", True),
        "TEXCOORD_0": accessor(uv, "2f", "VEC2"),
        "COLOR_0": accessor([(u, 1.0, v, 1.0) for u, v in uv], "4f", "VEC4"),
        "JOINTS_0": accessor([(0, 0, 0, 0)]*len(pos), "4H", "VEC4"),
        "WEIGHTS_0": accessor([(1, 0, 0, 0)]*len(pos), "4f", "VEC4")
    }
    indices = []
    for y in range(16):
        for x in range(16):
            k = y*17+x
            indices.extend((i,) for i in (k, k+1, k+17, k+17, k+1, k+18))
    triangles = accessor(indices, "H", "SCALAR")
    matrix = accessor([(1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1)], "16f", "MAT4")
    times = accessor([(0,), (.5,), (1,)], "f", "SCALAR", True)
    offsets = accessor([(0, 0, 0), (.25, .25, 0), (0, 0, 0)], "3f", "VEC3")
    doc.update(
        buffers=[{"uri":"geometry.bin", "byteLength": len(blob)}],
        meshes=[{"name":"Surface", "primitives":[{"attributes":attrs, "indices":triangles, "material":0}]}],
        materials=[{"name":"Ocean", "pbrMetallicRoughness":{"baseColorTexture":{"index":0}, "metallicFactor":0}}],
        textures=[{"source":0}], images=[{"uri":"textures/sea%20blue.png"}],
        nodes=[{"name":"Surface", "mesh":0, "skin":0}, {"name":"Joint"}],
        skins=[{"name":"Armature", "inverseBindMatrices":matrix, "joints":[1]}],
        animations=[{"name":"Wave", "channels":[{"sampler":0, "target":{"node":1, "path":"translation"}}],
                     "samplers":[{"input":times,"output":offsets,"interpolation":"LINEAR"}]}],
        scenes=[{"nodes":[0,1]}], scene=0)
    (root/"geometry.bin").write_bytes(blob)
    (root/"textures").mkdir()
    Image.new("RGB", (16, 16), "#62aafb").save(root/"textures"/"sea blue.png")
    (root/"surface.gltf").write_text(json.dumps(doc))
    return doc


async def main():
    root = Path(tempfile.mkdtemp(prefix="mesh-qa-",dir=Path.cwd()))
    print("QA", root, flush=True)
    doc = fixture(root)
    server = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().with_name("server.py")
    params = StdioServerParameters(command=sys.executable, args=["-B",str(server)],
                                   env={**os.environ, "STUDIO_BRIDGE_DIR":str(root)})
    async with stdio_client(params) as (rx,tx), ClientSession(rx,tx) as session:
        await session.initialize()
        assert "import_model" in {t.name for t in (await session.list_tools()).tools}

        async def call(tool, fail=False, **kwargs):
            result = await session.call_tool(tool,kwargs)
            body = result.content[0].text
            assert bool(result.isError)==fail, (tool,body[:1200])
            if not fail:
                print("OK",tool,flush=True)
                return json.loads(body)
        for link in ("https://example.invalid/not.png", "../test.png", "file:///tmp/out.png",
                     "%2e%2e/escape.png", "C:/other.png", "data:text/plain;base64,QQ=="):
            doc["images"][0]["uri"] = link
            (root/"bad.gltf").write_text(json.dumps(doc))
            await call("import_model",True,model="bad.gltf")
        (root/"bad.glb").write_bytes(b"glTF")
        await call("import_model",True,model="bad.glb")
        print("Rejected 6 invalid resources and 1 malformed binary", flush=True)
        gltf = await call("import_model",model="surface.gltf")
        print(gltf["imported"], gltf["warnings"],flush=True)
        for p in [root/"textures"/"sea blue.png", root/"geometry.bin"]:
            p.rename(p.with_suffix(".unavailable"))
        artifact = await call("export_model",blend=gltf["file"],format="glb",rigged=True)
        stats = artifact["gltf"]
        print(stats,artifact["warnings"],flush=True)
        assert stats["triangles"] == 512
        assert all(stats[k] for k in ("images","skins","joints","uv_primitives","weighted_primitives","animations"))
        packed = await call("import_model", model=artifact["file"])
        for result in [gltf,packed]:
            totals = result["imported"]
            assert totals["triangles"] == 512 and totals["vertices"] >= 289
            assert all(totals[k] for k in ("packed_images","materials","bones","weighted_meshes","uv_meshes","actions"))
            assert Path(result["report"]).is_file()
            assert not result["warnings"], result["warnings"]
        print("PASS textured glTF -> packed Blender -> GLB -> Blender",flush=True)


if __name__=="__main__":
    asyncio.run(main())

