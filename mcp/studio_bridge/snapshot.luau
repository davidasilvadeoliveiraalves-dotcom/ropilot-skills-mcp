local function uniqueChild(parent,name)
    local found=nil
    for _,child in ipairs(parent:GetChildren()) do
        if child.Name==name then
            assert(not found,"Ambiguous child "..name.." under "..parent:GetFullName())
            found=child
        end
    end
    return assert(found,"Missing child "..name.." under "..parent:GetFullName())
end
local root
if #options == 0 then
    local selected=game:GetService("Selection"):Get()
    assert(#selected==1,"Select exactly one model or part")
    root=selected[1]
else
    root = game
    for _,name in ipairs(options) do root = uniqueChild(root,name) end
end
assert(root and (root:IsA("Model") or root:IsA("BasePart")), "Select one model or part")
assert(root~=workspace,"Select a model inside Workspace")
local pivot = root:GetPivot()
local parts, joints, ids = {}, {}, {}
local all = root:GetDescendants()
table.insert(all,root)
for _,part in ipairs(all) do
    if part:IsA("BasePart") then
        assert(#parts<500,"Select a smaller model")
        local s,c = part.Size,part.Color
        local shape=part:IsA("Part") and part.Shape.Name or part.ClassName
        if part:FindFirstChildWhichIsA("DataModelMesh") then shape="MeshOverride" end
        table.insert(parts,{name=part.Name,shape=shape,
            cf={pivot:ToObjectSpace(part.CFrame):GetComponents()},size={s.X,s.Y,s.Z},color={c.R,c.G,c.B},
            transparency=part.Transparency,material=part.Material.Name,canCollide=part.CanCollide})
        ids[part]=#parts
    end
end
assert(#parts>0,"Selected model contains no parts")
local skipped=0
for _,j in ipairs(all) do
    if j:IsA("Motor6D") and ids[j.Part0] and ids[j.Part1] then
        table.insert(joints,{a=ids[j.Part0],b=ids[j.Part1],c0={j.C0:GetComponents()},c1={j.C1:GetComponents()}})
    elseif j:IsA("Motor6D") then skipped+=1
    end
end
return game:GetService("HttpService"):JSONEncode({parts=parts,joints=joints,skippedJoints=skipped,pivot={pivot:GetComponents()}})
