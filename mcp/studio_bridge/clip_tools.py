"""Offline sample_animation JSON to Roblox XML v4. See https://dom.rojo.space/xml.html."""
import io
import itertools
import json
import math
import struct
import xml.etree.ElementTree as ET

_FIELDS = "X Y Z R00 R01 R02 R10 R11 R12 R20 R21 R22".split()
_IDENTITY = (0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1)
_WARNING = (
    "Local file only. Roblox warns that .rbxmx files authored outside Studio may not "
    "upload or work. Verify the KeyframeSequence on the target rig in Studio before "
    "publishing. If needed, recreate it with animation_sequence and save from Studio."
)


def _name(value):
    if (not isinstance(value, str) or not value.strip() or len(value) > 80
            or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF
                   or ord(c) in (0xFFFE, 0xFFFF) for c in value)):
        raise ValueError("Names must be 1–80 printable XML characters")
    return value


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key in clip")
        result[key] = value
    return result


def _scalar(v):
    # Match the single-precision values Roblox reads from XML. Reject bool and overflow.
    if type(v) not in (float, int) or not -3.4028234663852886e38 <= v <= 3.4028234663852886e38:
        raise ValueError("Expected finite float32 component")
    return struct.unpack("<f", struct.pack("<f", v))[0]


def load_clip(path):
    """Read and validate a sample_animation file, preserving the original XYZW data."""
    with path.open("rb") as f:
        raw = f.read(500001)
    if len(raw) > 500000:
        raise ValueError("Use fewer samples or split clip")
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_unique)
    except RecursionError as exc:
        raise ValueError("Clip is nested too deeply") from exc
    if not isinstance(data, dict) or set(data) != {"root", "links", "frames"}:
        raise ValueError("Expected root, links, frames from sample_animation")
    root = _name(data["root"])
    links, frames = data["links"], data["frames"]
    if not isinstance(links, list) or not 1 <= len(links) <= 499:
        raise ValueError("Expected 1–499 joints from the Studio rig")
    seen = {root}
    for link in links:
        if not isinstance(link, list) or len(link) != 2:
            raise ValueError("Expected a pair of bone names")
        parent, child = map(_name, link)
        if parent not in seen or child in seen:
            raise ValueError("Expected unique child names in parent-first order")
        seen.add(child)
    seen.remove(root)
    if not isinstance(frames, list) or not 2 <= len(frames) <= 302:
        raise ValueError("Expected 2–302 samples")
    last = -1
    for index, sample in enumerate(frames):
        if not isinstance(sample, list) or len(sample) != 2:
            raise ValueError(f"Invalid frame {index}")
        t, poses = sample
        time = _scalar(t)
        if not (0 <= t <= 3600 and (index or t == 0) and time > last):
            raise ValueError("Times must start at zero and strictly increase in float32")
        last = time
        if not isinstance(poses, dict) or set(poses) != seen:
            raise ValueError(f"Expected every joint once in frame {index}")
        for pose in poses.values():
            if not isinstance(pose, list) or len(pose) != 7:
                raise ValueError("Expected translation XYZ and quaternion XYZW")
            for n in pose:
                _scalar(n)
            if abs(sum(n*n for n in pose[3:]) - 1) > .001:
                raise ValueError("Expected a unit quaternion")
    return data


def _matrix(pose):
    # The input is already in local Motor6D coordinates. Do not rotate axes again.
    q = pose[3:]
    length = math.hypot(*q)
    x, y, z, w = (v / length for v in q)
    return (*pose[:3],
            1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w),
            2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w),
            2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y))


def _encode(data, name, loop):
    if type(loop) is not bool:
        raise ValueError("Loop must be a boolean")
    refs = itertools.count(1)

    def item(kind, title):
        node = ET.Element("Item", {"class": kind, "referent": f"RBX{next(refs):032X}"})
        props = ET.SubElement(node, "Properties")
        ET.SubElement(props, "string", name="Name").text = title
        return node, props

    def pose(title, values):
        node, props = item("Pose", title)
        cf = ET.SubElement(props, "CoordinateFrame", name="CFrame")
        for tag, value in zip(_FIELDS, values):
            ET.SubElement(cf, tag).text = format(_scalar(value), ".9g")
        return node

    seq, props = item("KeyframeSequence", _name(name))
    ET.SubElement(props, "bool", name="Loop").text = "true" if loop else "false"
    root = data["root"]
    # Stream one frame at a time so a long animation does not retain every XML node.
    output = io.BytesIO()
    output.write(b'<roblox version="4">')
    header = ET.tostring(seq, encoding="utf-8")
    output.write(header.removesuffix(b"</Item>"))
    for time, poses in data["frames"]:
        frame, props = item("Keyframe", "Keyframe")
        ET.SubElement(props, "float", name="Time").text = format(_scalar(time), ".9g")
        nodes = {root: pose(root, _IDENTITY)}
        frame.append(nodes[root])
        for parent, child in data["links"]:
            nodes[child] = pose(child, _matrix(poses[child]))
            nodes[parent].append(nodes[child])
        output.write(ET.tostring(frame, encoding="utf-8"))
    output.write(b"</Item></roblox>")
    return output.getvalue()


def register(app, source, worker, job):
    @app.tool()
    def animation_export(clip: str, name: str, loop: bool = False) -> dict:
        """Save a sampled Motor6D clip as a local KeyframeSequence .rbxmx. Verify in Studio before use. No upload or AnimationId."""
        data = load_clip(source(clip, ".json"))
        xml = _encode(data, name, loop)
        path = job("animation") / "animation.rbxmx"
        with path.open("xb") as file:
            file.write(xml)
        return dict(file=str(path), bytes=len(xml), frames=len(data["frames"]),
                    bones=len(data["links"]), duration=data["frames"][-1][0], loop=loop,
                    asset_type="Animation", warning=_WARNING, uploaded=False)

