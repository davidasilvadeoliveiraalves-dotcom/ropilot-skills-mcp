import bpy, bmesh, json, sys, math, itertools, hashlib, struct
from pathlib import Path
from mathutils import Matrix, Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mesh_tools import gltf_report

request=Path(sys.argv[sys.argv.index("--")+1])
out=request.parent
job=json.loads(request.read_text(encoding="utf8"))
scene=bpy.context.scene
def require(test,reason):
    if not test: raise ValueError(reason)

def cf(v):
    require(len(v)==12 and all(type(x) in (float,int) and math.isfinite(x) for x in v),"Bad CFrame")
    return Matrix([list(v[3+i*3:6+i*3])+[v[i]] for i in range(3)]+[[0,0,0,1]])
Q=Matrix.Rotation(math.radians(90),4,"X")

def signature(me):
    # Object transforms and colors may change. Topology and local vertices may not.
    return hashlib.sha256(repr(([tuple(v.co) for v in me.vertices],
        [tuple(f.vertices) for f in me.polygons])).encode()).hexdigest()

def proxy():
    data=job["snapshot"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.render.fps=24
    col=bpy.data.collections.new("StudioParts")
    sc.collection.children.link(col)
    if "pivot" in data:
        cf(data["pivot"])
        sc["bridge_pivot"]=json.dumps(data["pivot"])
    matrices={}
    names={}
    proxies=[]
    for i,p in enumerate(data["parts"],1):
        n=p["name"]
        require(isinstance(n,str) and len(n)>0,"Invalid part")
        names[i]=n
        transform=Q@cf(p["cf"])
        matrices[i]=transform
        mesh=bpy.data.meshes.new(n)
        bm=bmesh.new()
        try:
            shape=p["shape"]
            if shape=="Ball": bmesh.ops.create_uvsphere(bm,u_segments=24,v_segments=12,radius=.5)
            elif shape=="Cylinder":
                bmesh.ops.create_cone(bm,cap_ends=True,segments=32,radius1=.5,radius2=.5,depth=1)
                bm.transform(Matrix.Rotation(math.pi/2,4,"Y"))
            elif shape in ("WedgePart","Wedge","CornerWedgePart","CornerWedge"):
                points=[(x,-.5,z) for x in (-.5,.5) for z in (-.5,.5)]
                points+= [(x,.5,.5) for x in (-.5,.5)] if shape.startswith("Wedge") else [(.5,.5,-.5)]
                bmesh.ops.convex_hull(bm,input=[bm.verts.new(p) for p in points])
                bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
            else:
                bmesh.ops.create_cube(bm,size=1)
                if shape!="Block": proxies.append(n)
            size=p["size"]
            require(len(size)==3 and all(0<v<1e6 for v in size),"Invalid dimensions")
            bm.transform(Matrix.Diagonal(Vector([*size,1])))
            bm.to_mesh(mesh)
        finally: bm.free()
        ob=bpy.data.objects.new(n,mesh)
        col.objects.link(ob)
        ob.matrix_world=transform
        ob["studio_class"]=shape
        ob["studio_material"]=p.get("material","")
        mat=bpy.data.materials.new(n+" Color")
        mat.use_nodes=True
        rgb=[(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in p["color"]]
        rgba=(*rgb,1-p.get("transparency",0))
        node=next(x for x in mat.node_tree.nodes if x.type=="BSDF_PRINCIPLED")
        node.inputs["Base Color"].default_value=rgba
        node.inputs["Alpha"].default_value=rgba[-1]
        mat.diffuse_color=rgba
        ob.data.materials.append(mat)
        ob["studio_index"]=i
        ob["bridge_geometry"]=signature(mesh)
        ob["bridge_name"]=n
        ob["bridge_object"]=ob.name
        ob["bridge_collision"]=p.get("canCollide",True)
    joints=data.get("joints",[])
    if joints:
        ids={j[a] for j in joints for a in ["a","b"]}
        roots=ids-{j["b"] for j in joints}
        require(len(roots)==1 and len({names[i] for i in ids})==len(ids),"Use one rig with unique part names")
        root=roots.pop()
        bones={}
        visited={root}
        links=[]
        arm=bpy.data.armatures.new("StudioRig")
        rig=bpy.data.objects.new("StudioRig",arm)
        col.objects.link(rig)
        bpy.context.view_layer.objects.active=rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        pending=list(joints)
        while pending:
            j=next((j for j in pending if j["a"] in visited),None)
            require(j is not None and j["b"] not in visited,"Invalid joint tree")
            a,b=j["a"],j["b"]
            joint=matrices[a]@cf(j["c0"])
            matrices[b]=joint@cf(j["c1"]).inverted()
            bone=arm.edit_bones.new(names[b])
            require(bone.name==names[b],"Use shorter distinct bone names")
            bone.head=joint.translation
            bone.tail=joint@Vector((0,.5,0))
            bone.matrix=joint
            if a in bones: bone.parent=bones[a]
            bones[b]=bone
            links.append([names[a],names[b]])
            visited.add(b)
            pending.remove(j)
        bpy.ops.object.mode_set(mode="OBJECT")
        rig["bridge_tree"]=json.dumps(dict(root=names[root],links=links))
        for ob in col.objects:
            i=ob.get("studio_index")
            if i in bones:
                ob.parent=rig
                ob.parent_type="BONE"
                ob.parent_bone=names[i]
        bpy.context.view_layer.update()
        for ob in col.objects:
            i=ob.get("studio_index")
            if i in bones: ob.matrix_world=matrices[i]
    bpy.context.view_layer.update()
    path=out/"studio.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    return dict(file=str(path),parts=len(names),joints=len(joints),bounding_proxies=proxies,skipped_joints=data.get("skippedJoints",0))

def sample():
    rigs=[o for o in scene.objects if o.type=="ARMATURE" and "bridge_tree" in o]
    require(len(rigs)==1,"Expected one Motor6D armature from studio_to_blend")
    rig=rigs[0]
    reference=None
    data=json.loads(rig["bridge_tree"])
    frames=[]
    fps=scene.render.fps/scene.render.fps_base
    for frame in [*range(job["start"],job["end"],job["step"]),job["end"]]:
        scene.frame_set(frame)
        if reference is None: reference=rig.matrix_world.copy()
        require(max(abs(x) for row in rig.matrix_world-reference for x in row)<1e-5,
            "Moving armature detected. Bake object motion onto pose bones before sampling.")
        poses={}
        for parent,name in data["links"]:
            bone=rig.pose.bones[name]
            require(not bone.constraints,"Bake constraints first")
            loc,q,scale=bone.matrix_basis.decompose()
            require(max(abs(v-1) for v in scale)<.0001,"Scale keys unsupported")
            poses[name]=[round(x,7) for x in (*loc,q.x,q.y,q.z,q.w)]
        frames.append([(frame-job["start"])/fps,poses])
    data["frames"]=frames
    path=out/"clip.json"
    path.write_text(json.dumps(data,separators=(',',':')),encoding="utf8")
    return dict(file=str(path),frames=len(frames),bones=len(data["links"]),duration=frames[-1][0])

def objects():
    name=job["collection"]
    require(not name or name in bpy.data.collections, "Unknown collection: "+name)
    items=bpy.data.collections[name].all_objects if name else scene.objects
    meshes=[o for o in items if o.type=="MESH" and o.name in scene.objects]
    require(meshes,"No meshes in scene/collection")
    return meshes,items

def bbox(o):
    points=[o.matrix_world@Vector(v) for v in o.bound_box]
    return [[f(p[i] for p in points) for i in range(3)] for f in (min,max)]

def inspect(meshes):
    graph=bpy.context.evaluated_depsgraph_get()
    rows=[]
    for ob in meshes:
        o=ob.evaluated_get(graph)
        me=o.data
        bm=bmesh.new()
        try:
            bm.from_mesh(me)
            bad=sum(not e.is_manifold for e in bm.edges)
            boundary=sum(e.is_boundary for e in bm.edges)
        finally: bm.free()
        tri=len(me.loop_triangles)
        rows.append(dict(name=o.name,triangles=tri,over_limit=tri>job["limit"],nonmanifold=bad,boundary=boundary,
                         materials=len(me.materials),uv=bool(me.uv_layers),bounds=bbox(o)))
    gaps=[]
    for a,b in itertools.combinations(rows[:500],2):
        l,h=a["bounds"]
        u,v=b["bounds"]
        d=math.sqrt(sum(max(0,l[i]-v[i],u[i]-h[i])**2 for i in range(3)))
        if 1e-6<d<=job["gap"]:gaps.append([a["name"],b["name"],round(d,6)])
    (out/"audit.json").write_text(json.dumps(dict(objects=rows,gaps=gaps)),encoding="utf8")
    return dict(objects=len(rows),triangles=sum(r["triangles"] for r in rows),over_limit=sum(r["over_limit"] for r in rows),
                nonmanifold=sum(r["nonmanifold"] for r in rows),gap_checks_first_n=min(500,len(rows)),
                near_gaps=len(gaps),gap_examples=gaps[:10],sample=rows[:10])

def import_model():
    path=Path(job["model_path"]).resolve(strict=True)
    require(path.is_file() and path.is_relative_to(out.parent) and path.suffix in {".glb",".gltf"},
            "Expected a staged glTF model")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    result=bpy.ops.import_scene.gltf(filepath=str(path),import_pack_images=True,merge_vertices=False,disable_bone_shape=True)
    require("FINISHED" in result,"glTF import failed")
    current=bpy.context.scene
    bpy.context.view_layer.update()
    meshes=[m for m in current.objects if m.type=="MESH"]
    rigs=[a for a in current.objects if a.type=="ARMATURE"]
    require(meshes,"No usable meshes imported")
    images=[i for i in bpy.data.images if i.source=="FILE"]
    for img in images:
        require(img.size[0]>0 and img.size[1]>0 and img.has_data,"Missing or unreadable texture: "+img.name)
        if not img.packed_file: img.pack()
        require(img.packed_file,"Could not pack texture: "+img.name)
    rows=[]
    for obj in meshes:
        mesh=obj.data
        rows.append(dict(name=obj.name,vertices=len(mesh.vertices),triangles=len(mesh.loop_triangles),
                         uv_sets=len(mesh.uv_layers),colors=len(mesh.color_attributes),
                         materials=len(mesh.materials),vertex_groups=len(obj.vertex_groups),bounds=bbox(obj)))
    bones=[dict(name=rig.name,bones=len(rig.data.bones)) for rig in rigs]
    stats=dict(mesh_instances=len(rows),vertices=sum(m["vertices"] for m in rows),
        triangles=sum(m["triangles"] for m in rows),uv_meshes=sum(m["uv_sets"]>0 for m in rows),
        color_meshes=sum(m["colors"]>0 for m in rows),weighted_meshes=sum(m["vertex_groups"]>0 for m in rows),
        materials=len(bpy.data.materials),packed_images=len(images),armatures=len(rigs),
        bones=sum(a["bones"] for a in bones),actions=len(bpy.data.actions))
    require(stats["triangles"]>0,"No triangle geometry found in the imported scene")
    expected=job["manifest"]
    warnings=[]
    for src,dst in (("uv_primitives","uv_meshes"),("color_primitives","color_meshes"),
                    ("skins","armatures"),("weighted_primitives","weighted_meshes"),
                    ("animations","actions"),("images","packed_images"),("materials","materials")):
        if expected[src] and not stats[dst]: warnings.append(f"Check {src}: none imported")
    if stats["mesh_instances"]!=expected["mesh_instances"]:
        warnings.append("Mesh instance count differs. Inspect the active scene and any additional scenes.")
    if expected["mesh_instances"]==expected["meshes"] and stats["triangles"]!=expected["triangles"]:
        warnings.append("Triangle count changed during import.")
    report=out/"import.json"
    report.write_text(json.dumps(dict(gltf=expected,imported=stats,objects=rows,armatures=bones,
                          warnings=warnings),ensure_ascii=False,allow_nan=False),encoding="utf8")
    blend=out/"studio-import.blend"
    require("FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(blend)),"Saving the imported scene failed")
    return dict(file=str(blend),report=str(report),gltf=expected,imported=stats,
                sample=rows[:5],armatures=bones[:10],warnings=warnings)

def export(meshes,items):
    bpy.ops.object.select_all(action="DESELECT")
    selected=list(meshes)
    rigs=set()
    if job["rigged"]:
        for mesh in meshes:
            parent=mesh.parent
            while parent:
                if parent.type=="ARMATURE": rigs.add(parent)
                parent=parent.parent
            rigs.update(m.object for m in mesh.modifiers if m.type=="ARMATURE" and m.object)
        require(rigs,"No associated armature for selected meshes. Check parenting or Armature modifiers.")
        selected+=sorted(rigs,key=lambda x:x.name)
    for ob in selected:
        require(ob.name in bpy.context.view_layer.objects,"Excluded object: "+ob.name)
        ob.hide_viewport=False
        ob.hide_select=False
        ob.hide_set(False)
        ob.select_set(True)
        require(ob.select_get(),"Object cannot be selected: "+ob.name)
    bpy.context.view_layer.objects.active=meshes[0]
    p=out/("model."+job["format"])
    if job["format"]=="glb":
        bpy.ops.export_scene.gltf(filepath=str(p),export_format="GLB",use_selection=True,
            export_apply=not job["rigged"],export_animations=job["rigged"],export_cameras=False,export_lights=False)
    else:
        bpy.ops.export_scene.fbx(filepath=str(p),use_selection=True,add_leaf_bones=False,
            use_mesh_modifiers=True,path_mode="COPY",embed_textures=True,bake_anim=job["rigged"])
    require(p.exists() and p.stat().st_size>100,"Export failed")
    if job["format"]=="glb":
        with p.open("rb") as stream:
            header=stream.read(20)
            require(header[:4]==b"glTF","Invalid GLB")
            doc=json.loads(stream.read(struct.unpack_from("<I",header,12)[0]))
        require(sum("mesh" in n for n in doc.get("nodes",[]))>=len(meshes),"Missing meshes in export")
        if rigs:
            for armature in rigs:
                joint_names={b.name for b in armature.data.bones}
                require(any("mesh" not in n and n.get("name") in joint_names for n in doc.get("nodes",[])),
                        "GLB has no matching bones for "+armature.name)
    answer=dict(file=str(p),bytes=p.stat().st_size,mesh_count=len(meshes),armatures=[r.name for r in rigs])
    if job["format"]=="glb":
        stats=gltf_report(doc)
        warnings=[]
        if any(m.data.uv_layers for m in meshes) and not stats["uv_primitives"]:
            warnings.append("UVs missing from GLB")
        if any(m.data.color_attributes for m in meshes) and not stats["color_primitives"]:
            warnings.append("Vertex colors missing from GLB")
        if any(s.material and s.material.node_tree and any(n.type=="TEX_IMAGE" and n.image
                for n in s.material.node_tree.nodes) for m in meshes for s in m.material_slots) and not stats["images"]:
            warnings.append("Texture nodes exist but the GLB contains no images. Check shader connections.")
        if rigs and any(m.vertex_groups for m in meshes) and not stats["weighted_primitives"]:
            warnings.append("Vertex groups exist but the GLB contains no skin weights")
        if rigs and any(r.animation_data and r.animation_data.action for r in rigs) and not stats["animations"]:
            warnings.append("The selected armature has an action but no animation was exported")
        answer.update(gltf=stats,warnings=warnings)
    return answer

def static_parts(meshes):
    require(len(meshes)<=500,"Select at most 500 parts")
    parts=[]
    pivot=json.loads(scene.get("bridge_pivot","[0,0,0,1,0,0,0,1,0,0,0,1]"))
    cf(pivot)
    scene.frame_set(job["frame"])
    graph=bpy.context.evaluated_depsgraph_get()
    for obj in meshes:
        label=obj.name
        shape=obj.get("studio_class","")
        if shape in ("Wedge","CornerWedge"): shape+="Part"
        require(shape in ("WedgePart","CornerWedgePart","Ball","Cylinder","Block"),
                f"{label}: not a supported Studio primitive. Use export_model.")
        require(not obj.modifiers and not obj.data.shape_keys and obj.get("bridge_geometry")==signature(obj.data),
                f"{label}: changed geometry or missing 1.1 metadata. Reimport the source or use export_model.")
        mat=obj.evaluated_get(graph).matrix_world
        local=Q.inverted()@mat
        pos,q,scale=local.decompose()
        require(min(scale)>0 and max(abs(x) for row in local-Matrix.LocRotScale(pos,q,scale) for x in row)<1e-5,
                f"{label}: negative scale or shear cannot be represented")
        lo,hi=[Vector([op(v.co[i] for v in obj.data.vertices) for i in range(3)]) for op in [min,max]]
        size=[(hi[i]-lo[i])*scale[i] for i in range(3)]
        require(all(.001<=v<=2048 for v in size),f"{label}: size exceeds Studio bounds")
        material=obj.active_material
        require(material and len(obj.material_slots)==1,f"{label}: expected one solid material")
        rgba=material.diffuse_color
        if material.use_nodes:
            shader=next((n for n in material.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
            require(shader and not shader.inputs["Base Color"].is_linked and not shader.inputs["Alpha"].is_linked,
                    f"{label}: use export_model for textures")
            rgba=[*shader.inputs["Base Color"].default_value[:3],shader.inputs["Alpha"].default_value]
        def srgb(x):return min(1,max(0,12.92*x if x<=.0031308 else 1.055*x**(1/2.4)-.055))
        parts.append(dict(name=obj["bridge_name"] if obj["bridge_object"]==label else label,shape=shape,
            cf=[*pos,*[v for row in q.to_matrix() for v in row]],size=size,
            material=obj.get("studio_material") or "Plastic",color=[srgb(v) for v in rgba[:3]],
            transparency=1-rgba[3],collide=bool(obj.get("bridge_collision",True))))
    return dict(parts=parts,pivot=pivot)

def render(meshes):
    scene.frame_set(job["frame"])
    graph=bpy.context.evaluated_depsgraph_get()
    for o in scene.objects:
        if o.type not in {"EMPTY","ARMATURE"}: o.hide_render=o not in meshes
    pts=[e.matrix_world@Vector(c) for o in meshes for e in [o.evaluated_get(graph)] for c in e.bound_box]
    center=Vector([(max(p[i] for p in pts)+min(p[i] for p in pts))/2 for i in range(3)])
    radius=max(.01,max((p-center).length for p in pts))
    cam=bpy.data.objects.new("BridgeCamera",bpy.data.cameras.new("BridgeCamera"))
    scene.collection.objects.link(cam)
    scene.camera=cam
    az,el=map(math.radians,[job["yaw"],job["elevation"]])
    direction=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
    cam.location=center+direction*radius*4
    cam.rotation_euler=(-direction).to_track_quat("-Z","Y").to_euler()
    cam.data.type="ORTHO"
    cam.data.clip_start=radius*.01
    cam.data.clip_end=radius*10
    inv=cam.rotation_euler.to_matrix().transposed()
    cam.data.ortho_scale=max(.01,2.18*max(abs((inv@(p-center))[i]) for p in pts for i in [0,1]))
    for xyz,power in [((-3,-4,5),480),((4,-1,2),190),((0,4,3),380)]:
        lamp=bpy.data.lights.new("Softbox","AREA")
        ob=bpy.data.objects.new("Softbox",lamp)
        scene.collection.objects.link(ob)
        ob.location=center+Vector(xyz)*radius
        ob.rotation_euler=(center-ob.location).to_track_quat("-Z","Y").to_euler()
        lamp.energy=power*radius**2
        lamp.size=4*radius
    scene.world=bpy.data.worlds.new("BridgeWorld")
    scene.world.color=(.22,.22,.22)
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=8
    scene.cycles.use_denoising=True
    scene.render.use_compositing=False
    scene.render.use_sequencer=False
    scene.render.use_border=False
    scene.render.resolution_x=scene.render.resolution_y=job["pixels"]
    scene.render.resolution_percentage=100
    scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGBA"
    p=out/"icon.png"
    scene.render.filepath=str(p)
    bpy.ops.render.render(write_still=True)
    require(p.exists(),"Render failed")
    return dict(file=str(p))

if job["op"]=="proxy": result=proxy()
elif job["op"]=="import": result=import_model()
elif job["op"]=="sample": result=sample()
else:
    if bpy.context.mode!="OBJECT": bpy.ops.object.mode_set(mode="OBJECT")
    meshes,items=objects()
    if job["op"]=="parts": result=static_parts(meshes)
    if job["op"]=="inspect": result=inspect(meshes)
    if job["op"]=="export": result=export(meshes,items)
    if job["op"]=="render": result=render(meshes)
(out/"result.json").write_text(json.dumps(result,allow_nan=False),encoding="utf8")


