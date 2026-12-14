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
local root=game
for _,n in ipairs(options) do root=uniqueChild(root,n) end
local issues,checked,total={},0,0
local function report(obj,why)
    total+=1
    if #issues<30 then table.insert(issues,{path=obj:GetFullName(),issue=why}) end
end
local objects=root:GetDescendants()
if root:IsA("GuiObject") then table.insert(objects,root) end
for _,obj in ipairs(objects) do
    if not obj:IsA("GuiObject") then continue end
    local p=obj
    local hidden,clipped=false,false
    local pos,size=obj.AbsolutePosition,obj.AbsoluteSize
    local skipX,skipY=false,false
    while p and p~=game do
        if (p:IsA("GuiObject") and not p.Visible)
          or (p:IsA("CanvasGroup") and p.GroupTransparency>=1)
          or (p:IsA("ScreenGui") and not p.Enabled) then hidden=true break end
        if p~=obj and p:IsA("GuiObject") and p.ClipsDescendants then
            if p:IsA("ScrollingFrame") and p.ScrollingEnabled then
                skipX=skipX or (p.ScrollingDirection~=Enum.ScrollingDirection.Y and p.AbsoluteCanvasSize.X>p.AbsoluteWindowSize.X)
                skipY=skipY or (p.ScrollingDirection~=Enum.ScrollingDirection.X and p.AbsoluteCanvasSize.Y>p.AbsoluteWindowSize.Y)
            end
            local rel=pos-p.AbsolutePosition
            local bounds=p.AbsoluteSize
            clipped=clipped or (not skipX and (rel.X< -1 or rel.X+size.X>bounds.X+1))
                or (not skipY and (rel.Y< -1 or rel.Y+size.Y>bounds.Y+1))
        end
        p=p.Parent
    end
    if hidden then continue end
    checked+=1
    if size.X<1 or size.Y<1 then report(obj,"zero-size") end
    if obj:IsA("GuiButton") and math.min(size.X,size.Y)<44 then report(obj,"target<44") end
    if (obj:IsA("TextLabel") or obj:IsA("TextButton") or obj:IsA("TextBox")) and not obj.TextFits then report(obj,"text") end
    if clipped then report(obj,"clipped") end
end
return {checked=checked,total=total,examples=issues}
