"""Bounded, static preview via Studio's in-memory EditableMesh API."""
import json
from pathlib import Path


def register(app, source, worker, job):
    @app.tool()
    def mesh_preview(blend: str, collection: str = "", frame: int = 1) -> str:
        """Generate Luau for an isolated Studio EditableMesh check. Edit validates, Client displays for 8 seconds. Includes evaluated faces, normals, UVs and vertex or solid colors. No persistent assets. Use GLB for textures, rigs or large scenes."""
        if not -1048574 <= frame <= 1048574:
            raise ValueError("Blender frame is out of range")
        source(blend, ".blend")
        result = worker("preview", blend, collection=collection, frame=frame)
        data = result["preview"]
        payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
        template = Path(__file__).with_name("preview.luau").read_text(encoding="utf8")
        # Only math data from Blender goes to Luau. Escape as JSON string literal.
        code = 'local meshData = game:GetService("HttpService"):JSONDecode(' + json.dumps(payload) + ')\n' + template
        if len(code.encode("utf8")) > 96000:
            raise ValueError("Preview code exceeds 96 KB. Pick a smaller collection or use export_model with GLB.")
        return code
