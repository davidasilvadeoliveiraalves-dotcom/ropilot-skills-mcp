local sim=options.theme=="simulator"
local rgb=Color3.fromRGB
local accent=sim and rgb(25,161,240) or rgb(33,73,121)
local face=sim and rgb(44,73,102) or rgb(48,73,98)
local chosen=sim and rgb(9,120,94) or rgb(29,91,162)
local function make(class,name,parent,props)
    local x=Instance.new(class)
    x.Name=name
    for k,v in pairs(props) do x[k]=v end
    x.Parent=parent
    return x
end
local function style(box,r)
    make("UICorner","Corner",box,{CornerRadius=UDim.new(0,r)})
    make("UIStroke","Edge",box,{Color=rgb(12,24,41),Thickness=sim and 3 or 1,ApplyStrokeMode=Enum.ApplyStrokeMode.Border})
end
local function label(class,name,parent,str,pos,size,color)
    local t=make(class,name,parent,{Text=str,Position=pos,Size=size,TextColor3=rgb(255,255,255),Font=sim and Enum.Font.GothamBlack or Enum.Font.GothamBold,TextScaled=true,TextWrapped=true,BackgroundColor3=color or accent,BackgroundTransparency=color and 0 or 1,BorderSizePixel=0})
    make("UITextSizeConstraint","Limits",t,{MinTextSize=11,MaxTextSize=sim and 24 or 19})
    if color then style(t,10) end
    return t
end
local gui=make("ScreenGui",options.name,nil,{ResetOnSpawn=false,ScreenInsets=Enum.ScreenInsets.CoreUISafeInsets})
make("BindableEvent","ItemActivated",gui,{})
gui:SetAttribute("ItemColor",face)
gui:SetAttribute("SelectedColor",chosen)
local panel=make("Frame","Panel",gui,{AnchorPoint=Vector2.new(.5,.5),Position=UDim2.fromScale(.5,.5),Size=UDim2.fromScale(.9,.82),BackgroundColor3=rgb(26,43,63),BackgroundTransparency=sim and .06 or 0,BorderSizePixel=0})
style(panel,14)
make("UISizeConstraint","Bounds",panel,{MaxSize=Vector2.new(640,500)})
local header=make("Frame","Header",panel,{Size=UDim2.new(1,0,0,64),BorderSizePixel=0,BackgroundColor3=accent})
style(header,12)
if sim then make("UIGradient","Shine",header,{Color=ColorSequence.new(rgb(255,255,255),rgb(142,190,255)),Rotation=90}) end
local title=label("TextLabel","Title",header,options.title,UDim2.fromOffset(22,8),UDim2.new(1,-96,0,48))
title.TextXAlignment=Enum.TextXAlignment.Left
title.Limits.MaxTextSize=sim and 30 or 24
if sim then make("UIStroke","TitleShadow",title,{Color=rgb(10,64,124),Thickness=2}) end
label("TextButton","Close",header,"×",UDim2.new(1,-54,0,10),UDim2.fromOffset(44,44),rgb(190,48,69))
local list=make("ScrollingFrame","Items",panel,{Position=UDim2.fromOffset(12,76),Size=UDim2.new(1,-24,1,-88),BackgroundTransparency=1,BorderSizePixel=0,ScrollBarThickness=5,ScrollingDirection=Enum.ScrollingDirection.Y,AutomaticCanvasSize=Enum.AutomaticSize.Y,CanvasSize=UDim2.new()})
make("UIListLayout","Layout",list,{Padding=UDim.new(0,10),SortOrder=Enum.SortOrder.LayoutOrder})
make("UIPadding","Margin",list,{PaddingLeft=UDim.new(0,5),PaddingTop=UDim.new(0,5),PaddingBottom=UDim.new(0,5)})
for i,str in ipairs(options.items) do
    local item=label("TextButton","Item"..i,list,str,UDim2.new(),UDim2.new(1,-16,0,56),face)
    item.LayoutOrder=i
    item.TextXAlignment=Enum.TextXAlignment.Left
    make("UIPadding","Inset",item,{PaddingLeft=UDim.new(0,58),PaddingRight=UDim.new(0,44)})
    local number=label("TextLabel","Number",item,string.format("%02d",i),UDim2.new(0,-48,.5,-17),UDim2.fromOffset(36,34),rgb(22,42,68))
    number.TextColor3=rgb(155,221,255)
    number.Limits.MaxTextSize=16
    number.Edge.Thickness=1
    local marker=make("Frame","Indicator",item,{AnchorPoint=Vector2.new(.5,.5),Position=UDim2.new(1,19,.5,0),Size=UDim2.fromOffset(16,16),BorderSizePixel=0,BackgroundColor3=rgb(18,38,58)})
    make("UICorner","Round",marker,{CornerRadius=UDim.new(1,0)})
    make("UIStroke","Ring",marker,{Color=rgb(141,183,210),Thickness=2})
    local dot=make("Frame","Dot",marker,{Position=UDim2.fromOffset(3,3),Size=UDim2.fromOffset(10,10),BorderSizePixel=0,BackgroundColor3=rgb(163,255,200),Visible=false})
    make("UICorner","Round",dot,{CornerRadius=UDim.new(1,0)})
end
local open=label("TextButton","Open",gui,options.title,UDim2.new(0,10,.5,-26),UDim2.fromOffset(120,52),accent)
open.Visible=false
local result={count=#gui:GetDescendants(),items=#options.items,installed=options.install}
if options.install then
    assert(not game:GetService("RunService"):IsRunning(),"Use Edit")
    local parent=game:GetService("StarterGui")
    assert(not parent:FindFirstChild(options.name),"Name taken")
    local scriptObject=Instance.new("LocalScript")
    scriptObject.Name="MenuController"
    scriptObject.Source=[[
local gui=script.Parent
local function toggle(visible)
    gui.Panel.Visible=visible
    gui.Open.Visible=not visible
end
gui.Open.Activated:Connect(function() toggle(true) end)
gui.Panel.Header.Close.Activated:Connect(function() toggle(false) end)
local selected=nil
local function paint(item,on)
    item.BackgroundColor3=gui:GetAttribute(on and "SelectedColor" or "ItemColor")
    item.Indicator.Dot.Visible=on
    item.Edge.Color=on and Color3.fromRGB(128,255,206) or Color3.fromRGB(12,24,41)
end
for _,item in ipairs(gui.Panel.Items:GetChildren()) do
    if item:IsA("TextButton") then
        item.Activated:Connect(function()
            if selected and selected~=item and selected.Parent then paint(selected,false) end
            selected=item
            paint(item,true)
            gui:SetAttribute("SelectedItem",item.Name)
            gui.ItemActivated:Fire(item.Name,item.LayoutOrder)
        end)
    end
end
]]
    scriptObject.Parent=gui
    gui.Parent=parent
    game:GetService("ChangeHistoryService"):SetWaypoint("Studio Bridge menu")
else
    gui:Destroy()
end
return result
