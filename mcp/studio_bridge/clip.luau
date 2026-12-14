local seq=Instance.new("KeyframeSequence")
seq.Name=options.name
seq.Loop=options.loop
for _,sample in ipairs(options.clip.frames) do
    local k=Instance.new("Keyframe")
    k.Time=sample[1]
    local root=Instance.new("Pose")
    root.Name=options.clip.root
    k:AddPose(root)
    local byName={[root.Name]=root}
    for _,link in ipairs(options.clip.links) do
        local p=Instance.new("Pose")
        p.Name=link[2]
        p.CFrame=CFrame.new(table.unpack(sample[2][p.Name]))
        byName[link[1]]:AddSubPose(p)
        byName[p.Name]=p
    end
    seq:AddKeyframe(k)
end
local total=#seq:GetKeyframes()
if options.install then
    assert(not game:GetService("RunService"):IsRunning(),"Use Edit")
    local parent=game:GetService("ServerStorage")
    assert(not parent:FindFirstChild(seq.Name),"Name taken")
    seq.Parent=parent
    game:GetService("ChangeHistoryService"):SetWaypoint("Studio Bridge animation")
else
    seq:Destroy()
end
return {frames=total,installed=options.install}
