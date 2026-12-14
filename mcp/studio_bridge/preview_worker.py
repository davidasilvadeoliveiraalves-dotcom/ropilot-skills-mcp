"""Blender-only evaluator for a transient EditableMesh geometry preview."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pack(values):
    result = tuple(round(x, 6) for x in values)
    require(all(math.isfinite(x) for x in result), "Non-finite mesh attribute")
    return result


def xyz(point):
    # Blender Z up, -Y forward to Roblox Y up, +Z forward.
    return pack((point.x, point.z, -point.y))


def channel(c):
    c = min(1, max(0, c))
    return round(255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055))


def material(slot):
    if slot is None:
        return (0.8, 0.8, 0.8, 1), False
    if slot.node_tree:
        shader = next((n for n in slot.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if shader:
            color, alpha = shader.inputs["Base Color"], shader.inputs["Alpha"]
            return (*color.default_value[:3], alpha.default_value), color.is_linked or alpha.is_linked
    return slot.diffuse_color[:], False


def build(job):
    scene = bpy.context.scene
    if bpy.context.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    name = job["collection"]
    if name:
        require(name in bpy.data.collections, "Unknown collection")
    objects = bpy.data.collections[name].all_objects if name else scene.objects
    objects = [o for o in objects if o.type == "MESH" and o.name in scene.objects]
    require(objects, "Select a collection with at least one mesh")
    fallback = "Select a smaller collection or use export_model with GLB."
    require(len(objects) <= 48, "Preview supports at most 48 objects. " + fallback)
    scene.frame_set(job["frame"])
    graph = bpy.context.evaluated_depsgraph_get()
    # Indexed attributes separate position, normal, UV and color at each face corner.
    data = dict(v=[], n=[], u=[], c=[], f=[], meshes=len(objects), approximate=0)
    tables = {key: {} for key in ("n", "u", "c")}

    def intern(key, value):
        if value not in tables[key]:
            data[key].append(value)
            tables[key][value] = len(data[key])
        return tables[key][value]

    for obj in objects:
        current = obj.evaluated_get(graph)
        mesh = current.data
        require(len(mesh.vertices) + len(data["v"]) <= 5000, "Preview vertex budget exceeded. " + fallback)
        require(len(mesh.loop_triangles) + len(data["f"]) <= 2000, "Preview triangle budget exceeded. " + fallback)
        require(len(mesh.loop_triangles), f"{obj.name} has no faces")
        transform = current.matrix_world
        linear = transform.to_3x3()
        require(abs(linear.determinant()) > 1e-12, "Apply nonzero object scale before preview")
        normals = linear.inverted().transposed()
        flip = linear.determinant() < 0
        ids = {}
        uv = mesh.uv_layers.active
        paint = mesh.color_attributes.active_color
        colors = {}
        for tri in mesh.loop_triangles:
            corners = list(tri.loops)
            if flip:
                corners.reverse()
            idx = tri.material_index
            if idx not in colors:
                slot = current.material_slots[idx].material if idx < len(current.material_slots) else None
                colors[idx], approximate = material(slot)
                if approximate:
                    data["approximate"] += 1
            row = []
            for corner in corners:
                vertex = mesh.loops[corner].vertex_index
                if vertex not in ids:
                    data["v"].append(xyz(transform @ mesh.vertices[vertex].co))
                    ids[vertex] = len(data["v"])
                normal = normals @ mesh.corner_normals[corner].vector
                require(normal.length_squared > 0, "Invalid corner normal. Clean degenerate faces first.")
                n = intern("n", xyz(normal.normalized()))
                u = 0
                if uv:
                    s, t = uv.data[corner].uv
                    u = intern("u", pack((s, 1 - t)))
                rgb = colors[idx]
                if paint and paint.domain in ("POINT", "CORNER"):
                    rgb = paint.data[corner if paint.domain == "CORNER" else vertex].color
                c = intern("c", (*[channel(v) for v in rgb[:3]], round(max(0, min(1, rgb[3])) * 255)))
                row.extend((ids[vertex], n, u, c))
            a, b, c = (Vector(data["v"][row[i] - 1]) for i in (0, 4, 8))
            require((b - a).cross(c - a).length_squared > 1e-20, "Degenerate triangle. Clean the mesh before preview.")
            data["f"].append(row)
    # Center all objects together in the preview, preserving their relative transforms.
    spans = [(min(col), max(col)) for col in zip(*data["v"])]
    require(max(hi - lo for lo, hi in spans) <= 2048, "Combined preview exceeds 2048 studs. " + fallback)
    center = [(a + b) / 2 for a, b in spans]
    data["v"] = [pack(p - q for p, q in zip(v, center)) for v in data["v"]]
    return {"preview": data}


request = Path(sys.argv[sys.argv.index("--") + 1])
result = build(json.loads(request.read_text(encoding="utf8")))
(request.parent / "result.json").write_text(json.dumps(result, allow_nan=False), encoding="utf8")
