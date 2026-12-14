r"""Local tests. Run with .venv\Scripts\python.exe -B test_clip.py from the bridge directory."""
import asyncio
import json
import math
from pathlib import Path
import random
import tempfile
import unittest
import xml.etree.ElementTree as ET

from mcp.server.fastmcp import FastMCP
from clip_tools import load_clip, register, _encode


def sample():
    s = math.sqrt(.5)
    return {"root": "Base", "links": [["Base", "Arm"], ["Arm", "Mão & <dedos>"]],
            "frames": [
                [0, {"Arm": [0,0,0,0,0,0,1], "Mão & <dedos>": [1,2,3,1,0,0,0]}],
                [.5, {"Arm": [4,5,-6,0,0,s,s], "Mão & <dedos>": [-3,5,0,0,-s,0,s]}],
                [1, {"Arm": [0,0,0,0,0,0,-1], "Mão & <dedos>": [1,2,3,-1,0,0,0]}]]}


def read_frame(pose):
    cf = pose.find('Properties/CoordinateFrame[@name="CFrame"]')
    if [tag.tag for tag in cf] != "X Y Z R00 R01 R02 R10 R11 R12 R20 R21 R22".split():
        raise AssertionError("CFrame layout")
    return [float(tag.text) for tag in cf]


def children(item):
    return {p.findtext('Properties/string[@name="Name"]'): p for p in item.findall('Item')}


class ExportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.clip = self.directory / "poses.json"

    def save(self, data):
        self.clip.write_text(json.dumps(data), encoding="utf8")
        return load_clip(self.clip)

    def test_mcp_roundtrip(self):
        self.save(sample())
        def source(name, ext):
            self.assertEqual((name, ext), ("poses.json", ".json"))
            return self.clip
        def job(prefix):
            return Path(tempfile.mkdtemp(prefix=prefix, dir=self.directory))
        app = FastMCP("test_clip")
        register(app, source, None, job)
        async def call():
            return await app.call_tool("animation_export", {
                "clip": self.clip.name, "name": 'Ação "A" & <B>', "loop": True})
        result = asyncio.run(call())
        out = result[1] if isinstance(result, tuple) else json.loads(result[0].text)
        self.assertEqual((out["frames"], out["bones"], out["duration"]), (3,2,1))
        self.assertFalse(out["uploaded"])
        self.assertIn("Studio", out["warning"])
        xml = Path(out["file"]).read_bytes()
        self.assertEqual(len(xml), out["bytes"])
        doc = ET.fromstring(xml)
        self.assertEqual((doc.tag, doc.get("version")), ("roblox", "4"))
        items = list(doc.iter("Item"))
        self.assertEqual(len(items), 13)
        self.assertEqual(len(set(item.get("referent") for item in items)), len(items))
        self.assertTrue(all(len(i.findall("Properties"))==1 for i in items))
        seq, = doc.findall("Item")
        self.assertEqual(seq.get("class"), "KeyframeSequence")
        self.assertEqual(seq.findtext('Properties/string[@name="Name"]'), 'Ação "A" & <B>')
        self.assertEqual(seq.findtext('Properties/bool[@name="Loop"]'), "true")
        keys = seq.findall("Item")
        self.assertEqual([float(k.findtext('Properties/float[@name="Time"]')) for k in keys], [0,.5,1])
        for key in keys:
            self.assertEqual(key.get("class"), "Keyframe")
            root = children(key)["Base"]
            self.assertEqual(root.get("class"), "Pose")
            self.assertEqual(read_frame(root), [0,0,0,1,0,0,0,1,0,0,0,1])
        arm = children(children(keys[1])["Base"])["Arm"]
        hand = children(arm)["Mão & <dedos>"]
        for node, expected in [(arm,[4,5,-6,0,-1,0,1,0,0,0,0,1]),
                               (hand,[-3,5,0,0,0,-1,0,1,0,1,0,0])]:
            for a,b in zip(read_frame(node), expected):
                self.assertAlmostEqual(a,b,6)

    def test_oblique_rotations(self):
        # Compare XML rotation matrices to Rodrigues' formula, independent of XYZW expansion.
        rng = random.Random(109)
        clip = sample()
        clip["frames"] = []
        expected = []
        for i in range(50):
            raw = [rng.uniform(-1,1) for _ in range(3)]
            axis = [n/math.hypot(*raw) for n in raw]
            theta = rng.uniform(-math.pi,math.pi)
            q = [n*math.sin(theta/2) for n in axis] + [math.cos(theta/2)]
            p = [i,0,0]+q
            clip["frames"].append([i/24,{"Arm":p,"Mão & <dedos>":p}])
            x,y,z = axis
            skew = ((0,-z,y),(z,0,-x),(-y,x,0))
            c,s = math.cos(theta),math.sin(theta)
            expected.append([i,0,0]+[c*(j==k)+(1-c)*axis[j]*axis[k]+s*skew[j][k]
                                      for j in range(3) for k in range(3)])
        doc = ET.fromstring(_encode(self.save(clip),"Pose",False))
        for key, values in zip(doc.findall("Item/Item"), expected, strict=True):
            actual=read_frame(children(children(key)["Base"])["Arm"])
            for a,b in zip(actual, values, strict=True):
                self.assertAlmostEqual(a,b,6)

    def test_rejects_bad_files(self):
        for bad in [b'{"root":"a","root":"b"}',b" "*500001,b"{}"]:
            self.clip.write_bytes(bad)
            with self.assertRaises(ValueError):
                load_clip(self.clip)
        for path, bad in [
            (["root"],"\ud800"),(["root"],"bad\x00"),
            (["links"],[]),(["links",0],["Base","Base"]),
            (["links",1],["Unknown","A"]),(["links",1],["Arm","Arm"]),
            (["frames",0,0],True),(["frames",0,0],.01),(["frames",1,0],float("nan")),
            (["frames",2,0],.50000000001),(["frames",2,0],.1),
            (["frames",1,1],{}),(["frames",1,1,"Arm"],[1,2,3]),
            (["frames",1,1,"Arm",0],float("inf")), (["frames",1,1,"Arm",2],1e50),
            (["frames",1,1,"Arm",3],True),(["frames",1,1,"Arm",6],.1)]:
            data = sample()
            parent = data
            for key in path[:-1]:
                parent = parent[key]
            parent[path[-1]] = bad
            with self.subTest(path=path,bad=bad), self.assertRaises(ValueError):
                self.save(data)
        for name in ("", " \t", "A\0", "\ufffe", "\ud800"):
            with self.assertRaises(ValueError):
                _encode(sample(), name, False)


if __name__ == "__main__":
    unittest.main()

