local service=game:GetService("AssetService")
local run=game:GetService("RunService")
assert(run:IsStudio(),"Studio only")
local em,part,gui
local function release()
    if gui then gui:Destroy() gui=nil end
    if part then part:Destroy() part=nil end
    if em then em:Destroy() em=nil end
end

local function build()
    em=assert(service:CreateEditableMesh(),"Check Studio mesh access and EditableMesh memory")
    local verts,normals,uvs,colors={},{},{},{}
    for i,v in ipairs(meshData.v) do verts[i]=em:AddVertex(Vector3.new(v[1],v[2],v[3])) end
    for i,n in ipairs(meshData.n) do normals[i]=em:AddNormal(Vector3.new(n[1],n[2],n[3])) end
    for i,u in ipairs(meshData.u) do uvs[i]=em:AddUV(Vector2.new(u[1],u[2])) end
    for i,c in ipairs(meshData.c) do colors[i]=em:AddColor(Color3.fromRGB(c[1],c[2],c[3]),c[4]/255) end
    local mapped=0
    for i,t in ipairs(meshData.f) do
        local id=em:AddTriangle(verts[t[1]],verts[t[5]],verts[t[9]])
        em:SetFaceNormals(id,{normals[t[2]],normals[t[6]],normals[t[10]]})
        em:SetFaceColors(id,{colors[t[4]],colors[t[8]],colors[t[12]]})
        if t[3]~=0 then
            em:SetFaceUVs(id,{uvs[t[3]],uvs[t[7]],uvs[t[11]]})
            assert(#em:GetFaceUVs(id)==3,"UV mismatch")
            mapped+=1
        end
        if i%250==0 then task.wait() end
    end
    local size=em:GetSize()
    local summary={
        vertices=#em:GetVertices(),triangles=#em:GetFaces(),uvFaces=mapped,
        objects=meshData.meshes,colors=#colors,normals=#normals,
        approximateMaterials=meshData.approximate,extent={size.X,size.Y,size.Z},
        persistent=false,previewSeconds=0
    }
    assert(summary.triangles==#meshData.f and summary.vertices==#meshData.v,"Topology mismatch")
    part=assert(service:CreateMeshPartAsync(Content.fromObject(em)),"Could not create a transient MeshPart")
    part.Name="BridgePreviewMesh"
    part.Color=Color3.new(1,1,1)
    part.Anchored=true
    part.CanCollide=false
    part.CanTouch=false
    part.CanQuery=false
    part.CFrame=CFrame.new()
    if run:IsRunning() and run:IsClient() then
        local player=game:GetService("Players").LocalPlayer
        local parent=player and player:FindFirstChildOfClass("PlayerGui")
        assert(parent,"PlayerGui unavailable")
        gui=Instance.new("ScreenGui")
        gui.Name="StudioBridgePreview"
        gui.DisplayOrder=1000
        local viewport=Instance.new("ViewportFrame")
        viewport.AnchorPoint=Vector2.new(0.5,0.5)
        viewport.Position=UDim2.fromScale(0.5,0.5)
        viewport.Size=UDim2.fromScale(0.76,0.76)
        viewport.BackgroundColor3=Color3.fromRGB(28,37,48)
        viewport.Ambient=Color3.fromRGB(158,164,177)
        viewport.LightDirection=Vector3.new(-1,-1,-0.5)
        viewport.Parent=gui
        local camera=Instance.new("Camera")
        camera.FieldOfView=36
        camera.Parent=viewport
        viewport.CurrentCamera=camera
        part.Parent=viewport
        gui.Parent=parent
        local extent=viewport.AbsoluteSize
        local aspect=math.clamp(extent.X/math.max(extent.Y,1),0.1,1)
        local distance=math.max(0.3,size.Magnitude*1.83/aspect)
        camera.CFrame=CFrame.lookAt(Vector3.new(1,0.65,1).Unit*distance,Vector3.zero)
        summary.previewSeconds=8
    end
    return summary
end

local success,result=pcall(build)
if not success then
    release()
    error(result)
end
if gui then task.delay(8,release) else release() end
return result
