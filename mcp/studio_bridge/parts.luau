local m=Instance.new("Model")
m.Name=options.name
m:SetAttribute("StudioBridgeStatic",true)
local origin=CFrame.new(table.unpack(options.pivot))
for _,p in ipairs(options.parts) do
    local shape=p.shape
    local wedge=shape=="WedgePart" or shape=="CornerWedgePart"
    local part=Instance.new(wedge and shape or "Part")
    part.Name=p.name
    if not wedge then part.Shape=Enum.PartType[shape] end
    part.Anchored=true
    part.CanCollide=p.collide
    part.Size=Vector3.new(table.unpack(p.size))
    assert((part.Size-Vector3.new(table.unpack(p.size))).Magnitude<0.001,"Part size clamped by Studio")
    part.CFrame=origin*CFrame.new(table.unpack(p.cf))
    part.Color=Color3.new(table.unpack(p.color))
    part.Transparency=p.transparency
    part.Material=Enum.Material[p.material]
    part.Parent=m
end
m.WorldPivot=origin
local _,size=m:GetBoundingBox()
local result={installed=options.install,parts=#m:GetChildren(),size={size.X,size.Y,size.Z}}
if options.install then
    assert(not game:GetService("RunService"):IsRunning(),"Use Edit")
    assert(not workspace:FindFirstChild(m.Name),"Name taken in Workspace")
    m.Parent=workspace
    game:GetService("ChangeHistoryService"):SetWaypoint("Studio Bridge static model")
else
    m:Destroy()
end
return result
