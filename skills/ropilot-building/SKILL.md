---
name: ropilot-building
description: "Montar mapas, obbies, terrenos e cenários no Roblox Studio com o MCP nativo. Posicionar modelos e validar escala, colisões e circulação."
---

# Construção

## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

## Composição

Planeje a rota de spawn, referências de escala, marcos e circulação. Use Parts para arquitetura modular e bloqueio, Terrain para relevo e água. Para objetos 3D detalhados consulte `$ropilot-modeling`. Confirme a seleção via game:GetService("Selection"):Get() em Edit quando a posição depender dela.

- Find the surface you build on with a downward `workspace:Raycast` in
  `execute_luau`, and build beside existing things, not
  through them.
- Match what is there: the materials, colours, part sizes and grid of the
  existing map, and any folders the project uses (`Workspace.Map`,
  `Workspace.Obby.Stages`). Reuse existing models and templates before
  making new ones.
- Wrap edit-mode building in a ChangeHistoryService recording so the user can
  undo it in one step:

```lua
local CHS = game:GetService("ChangeHistoryService")
local id = CHS:TryBeginRecording("Build arena")
-- ...create and parent instances...
if id then CHS:FinishRecording(id, Enum.FinishRecordingOperation.Commit) end
```

## Scale

- A character is about 5 studs tall and 2 studs wide; 1 stud is about
  0.28 m. Doors about 4 x 7-8 studs, ceilings 10-14 studs, stairs about
  1 stud rise per 1.5-2 studs of run, walkways at least 4-6 studs wide.
- With default movement (`WalkSpeed` 16, gravity 196.2, and `JumpPower` 50
  or `JumpHeight` 7.2) a jump rises about 6-7 studs and carries about 8
  studs across flat ground. Read the project's `StarterPlayer` values before
  sizing obby gaps, and keep required jumps comfortably inside the limit.
- Work on a grid: whole or half-stud sizes and positions, walls 1 stud
  thick, floor tiles at round sizes. It keeps parts aligned and editable.

## Anchoring and physics

- Anything that should not move: `Anchored = true`. Unanchored parts fall,
  get pushed by players, and cost physics time.
- Moving assemblies: weld parts to one root (`WeldConstraint`), anchor or
  unanchor only the root, and move it with the model's `PrimaryPart`.
- `CanCollide = false` for decoration players should pass through,
  `CanQuery = false` for things raycasts should ignore, `CanTouch = false`
  where no `Touched` handler needs it. Invisible zones are
  `Transparency = 1`, `CanCollide = false`, `Anchored = true`.
- `Massless = true` on welded decoration so it doesn't change how a vehicle
  or tool handles.

## Models and hierarchy

- Group each object in a `Model` with a clear name, and nest related models
  in Folders (`Map/Spawn`, `Map/Arena/Walls`). No loose parts named "Part".
- Set `Model.PrimaryPart` to a stable root part (often an invisible
  bounding box or the base). Check the model pivot and move it with
  `model:PivotTo(cf)`.
- Use `model:GetBoundingBox()` / `GetExtentsSize()` to place one model
  relative to another, for example resting its bottom on a surface.
- Mark placements code needs with an Attachment or a named invisible part
  (spawn points, checkpoints, item spawns) rather than hardcoded
  coordinates.

## Materials and colour

- Use `Material` (`SmoothPlastic`, `Concrete`, `Wood`, `Slate`, `Grass`,
  `Metal`, `Neon` for glow) plus `Color`; `MaterialVariant` if the project has
  custom materials.
- Pick a palette of 3-5 colours per area: a dark base, a mid tone, a light
  accent, and one bright colour for things players must notice (goals, hazards,
  checkpoints). Hazards read as hazards (red/orange `Neon`, or the project's
  convention).
- Vary large surfaces a little (two close shades, a trim line, a material
  change) instead of one flat colour. Neon sparingly: it blooms.

## Terrain vs parts

- Terrain for natural ground, hills, water, sand and caves:
  `workspace.Terrain:FillBlock(cframe, size, Enum.Material.Grass)`,
  `FillBall`, `FillCylinder`, `FillWedge`, and `ReplaceMaterial` to repaint.
  Water is a terrain material, not a blue part.
- Parts for anything with straight edges, anything code moves, and gameplay
  surfaces that need exact sizes.
- Terrain is voxels of 4 studs; small terrain details look lumpy. Don't
  layer parts and terrain at the same height where they z-fight.

## Collision groups

- Register groups with `PhysicsService:RegisterCollisionGroup("Players")`,
  set pairs with `PhysicsService:CollisionGroupSetCollidable(a, b, false)`,
  and assign with `part.CollisionGroup = "Players"`. Do this in a server
  script at startup, not by hand per part.
- Typical uses: players pass through each other, pets or NPCs ignore players,
  a door blocks some players and not others.

## Streaming and performance

- If `Workspace.StreamingEnabled` is on, parts far from a player may not
  exist on that client. Client code must `WaitForChild` or listen for
  instances, never assume a distant part is there. Set
  `Model.ModelStreamingMode = Atomic` for models whose parts must arrive
  together, `Persistent` only for the few the client always needs.
- Fewer, larger parts beat many small ones. Use one part for a long wall, not
  a row of bricks. Union or mesh dense detail.
- `CastShadow = false` on small or repeated decoration and anything
  underground.
- Large maps: keep `StreamingEnabled` on (the default for new places) and
  the streaming radii no larger than the game needs. Foliage and decorative
  meshes players never touch get `CanCollide`, `CanTouch` and `CanQuery`
  false and `CollisionFidelity = Box` (set in edit mode).
- Use few particle emitters with modest `Rate`, and don't change emitter
  properties every frame.
- Mark generated assets with a stable attribute. On repeat runs verify ownership and preserve manual edits. Never replace a model based on its name alone.
- Para devolver uma montagem de primitivas capturadas pelo Studio Bridge, siga o fluxo estático de `blend_to_studio` em `$ropilot-modeling`. Confira posição, colisão e escala antes de instalar.

## Check it

Look at the result with `screen_capture`
from a couple of views and fix gaps, overlaps and floating parts. For a map,
inspect the view at spawn and after turning toward the first destination.
Compare with the reference or brief. Improve the weakest view with a clear
landmark, depth, light or distinctive details along the route. Check that
players can still see where to go and move freely. State size and placement
assumptions.

## Studio Bridge 2.0

Para peças simples use o fluxo de Parts. Para estruturas detalhadas use `import_model` em exportações glTF autorizadas ou `export_model` em arquivos Blender. Verifique uma coleção pequena com `mesh_preview` e compare sua escala. Para colocar um modelo já aprovado use `asset_insert` com position=[x,y,z] no centro inferior e o identificador receipt. Confira verification, colisão, ancoragem e visibilidade com screen_capture. Nunca substitua o mapa nem presuma que a posição inicial automática está no chão.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
