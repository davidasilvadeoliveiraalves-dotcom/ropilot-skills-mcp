"""Studio Bridge glTF intake. Usable in Blender's Python without MCP dependencies."""
import base64
import json
import re
import struct
from pathlib import Path
from urllib.parse import unquote

MAX_BYTES = 256 * 1024 * 1024
MAX_JSON = 96 * 1024 * 1024
BINARY = ("application/octet-stream", "application/gltf-buffer")
IMAGE = ("image/png", "image/jpeg", "image/webp")


def require(value, message):
    if not value:
        raise ValueError(message)


def _read_model(path):
    size = path.stat().st_size
    require(0 < size <= MAX_BYTES, "Models must be 1 byte to 256 MiB")
    binary = b""
    if path.suffix.lower() == ".glb":
        with path.open("rb") as f:
            header = f.read(20)
            require(len(header) == 20, "Truncated GLB")
            magic, version, length, count, kind = struct.unpack("<4sIII4s", header)
            require((magic, version, length, kind) == (b"glTF", 2, size, b"JSON"),
                    "Expected a glTF 2.0 binary with a JSON chunk")
            require(0 < count <= MAX_JSON and count % 4 == 0 and count <= size-20, "Invalid JSON chunk")
            doc = json.loads(f.read(count).decode("utf8"))
            binary = f.read()
            if binary:
                require(len(binary) >= 8, "Truncated BIN header")
                n, kind = struct.unpack("<I4s", binary[:8])
                require(kind == b"BIN\x00" and n == len(binary)-8 and n % 4 == 0,
                        "Invalid BIN chunk or unsupported extra chunks")
    else:
        require(size <= MAX_JSON, "glTF JSON over 96 MiB. Save a binary GLB instead")
        doc = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(doc, dict) and doc.get("asset", {}).get("version") == "2.0", "Expected glTF 2.0")
    return doc, binary


def gltf_report(doc):
    """Geometry statistics in the source format, before optional importer splits."""
    accessors = doc.get("accessors", [])
    vertices, triangles, primitives, uv, colors, weighted, morph, others = (0,) * 8
    for mesh in doc.get("meshes", []):
        shared = set()
        for prim in mesh.get("primitives", []):
            attr = prim["attributes"]
            xyz = attr["POSITION"]
            position_count = accessors[xyz]["count"]
            if xyz not in shared:
                vertices += position_count
                shared.add(xyz)
            count = accessors[prim["indices"]]["count"] if "indices" in prim else position_count
            mode = prim.get("mode", 4)
            if mode == 4:
                triangles += count // 3
            elif mode in (5, 6):
                triangles += max(0, count-2)
            else:
                others += 1
            primitives += 1
            uv += int("TEXCOORD_0" in attr)
            colors += int("COLOR_0" in attr)
            weighted += int("WEIGHTS_0" in attr and "JOINTS_0" in attr)
            morph += len(prim.get("targets", []))
    return dict(meshes=len(doc.get("meshes", [])), mesh_instances=sum("mesh" in n for n in doc.get("nodes", [])),
                vertices=vertices, triangles=triangles, primitives=primitives, uv_primitives=uv, color_primitives=colors,
                weighted_primitives=weighted, morph_targets=morph, other_primitives=others,
                materials=len(doc.get("materials", [])), textures=len(doc.get("textures", [])),
                images=len(doc.get("images", [])), skins=len(doc.get("skins", [])),
                animations=len(doc.get("animations", [])), joints=sum(len(x["joints"]) for x in doc.get("skins", [])))


def _staged_model(model, source, job):
    path = source(model, ".glb .gltf")
    doc, binary = _read_model(path)
    stats = gltf_report(doc)
    require(stats["triangles"] > 0, "No triangles in glTF")
    require(stats["triangles"] <= 8_000_000 and stats["vertices"] <= 8_000_000,
            "Model too large for one import. Split the file in Studio")
    require(len(doc.get("nodes", [])) <= 50000, "Too many glTF nodes")
    # Rebuild only local, validated resource locations. External files are
    # copied into a fresh isolated job, never passed through as user URIs.
    resources = []
    total = path.stat().st_size
    known = set()
    for group in ("buffers", "images"):
        is_image = group == "images"
        for index, entry in enumerate(doc.get(group, [])):
            known.add(id(entry))
            if "uri" not in entry:
                if is_image:
                    require("bufferView" in entry and entry.get("mimeType") in IMAGE, "Unsupported embedded image")
                else:
                    require(index == 0 and binary and 0 < entry["byteLength"] <= len(binary)-8,
                            "Missing geometry buffer")
                continue
            uri = entry["uri"]
            require(isinstance(uri, str) and uri, "Invalid resource location")
            if uri.startswith("data:"):
                head, comma, body = uri.partition(",")
                require(comma and head.endswith(";base64") and head[5:-7] in (IMAGE if is_image else BINARY),
                        "Unsupported embedded URI")
                length = len(base64.b64decode(body, validate=True))
            else:
                require(len(uri) <= 4096, "Resource path too long")
                rel = unquote(uri, errors="strict")
                require(rel and not re.search(r"[:\\?#%\x00-\x1f]", rel) and
                        not rel.startswith("/") and ".." not in rel.split("/"), "Unsafe resource path")
                candidate = path.parent / rel
                require(not any(segment.endswith((" ", ".")) for segment in rel.split("/") if segment != "."),
                        "Ambiguous resource path")
                sub = source(str(candidate), ".png .jpeg .jpg .webp" if is_image else ".bin")
                require(sub.is_relative_to(path.parent), "Resource must stay in the model folder")
                length = sub.stat().st_size
                total += length
                require(total <= MAX_BYTES, "Assets and dependencies exceed 256 MiB")
                leaf = f"{group}-{index}{sub.suffix.lower()}"
                resources.append((leaf, sub))
                entry["uri"] = leaf
            require(length > 0 and (is_image or 0 < entry["byteLength"] <= length), "Empty or truncated asset")
    # Some extensions use their own URI fields. Do not hand those to an importer.
    pending = [doc]
    while pending:
        v = pending.pop()
        if isinstance(v, dict):
            require("uri" not in v or id(v) in known, "Unsupported extension resource")
            pending.extend(v.values())
        elif isinstance(v, list):
            pending.extend(v)
    stage = job("gltf-input")
    for leaf, data in resources:
        (stage/leaf).write_bytes(data.read_bytes())
    target = stage / ("source" + path.suffix.lower())
    payload = json.dumps(doc, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
    if target.suffix == ".glb":
        payload += b" " * (-len(payload) % 4)
        header = struct.pack("<4sIII4s", b"glTF", 2, len(payload)+len(binary)+20, len(payload), b"JSON")
        with target.open("xb") as f:
            f.write(header)
            f.write(payload)
            f.write(binary)
    else:
        target.write_bytes(payload)
    return target, stats


def register(app, source, worker, job):
    @app.tool()
    def import_model(model: str) -> dict:
        """Import a trusted Studio .glb or .gltf export into a new packed Blender file. Place .bin and image sidecars under the model directory. Compare gltf vs imported totals and inspect warnings. No uploads or live scene changes."""
        target, manifest = _staged_model(model, source, job)
        return worker("import", model_path=str(target), manifest=manifest)

