---
name: ropilot-scripting
description: "Programar e testar Luau, scripts, módulos, eventos remotos e replicação no Roblox Studio com os conectores nativos."
---

# Scripts Luau

## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

Procure código com `script_search` e `script_grep`, leia com `script_read` e use `multi_edit` para alterações pontuais. Para arquivos sincronizados siga o fluxo local. Evite gravação dupla e releia a alteração antes de testar. Use o guia [Testes no Studio](references/playtest.md).

## Match the project first

- Read similar code before writing new code, and follow its framework
  (Knit services/controllers, a custom loader, plain ModuleScripts), naming,
  folder layout and utilities (`std.SimpleTween`, `std.FormatTime`,
  `std.FormatNumber`, data controllers). Use existing config/constants modules
  instead of new hardcoded numbers.
- Check live Studio paths with the Studio tools before referencing any
  instance in code (`search_game_tree`, `inspect_instance`). Search the
  project for every other place that needs the same change.

## Where code lives

- Server `Script`s and server-only modules: `ServerScriptService`.
- `LocalScript`s and client modules: `StarterPlayer.StarterPlayerScripts`
  (`StarterCharacterScripts` only for code that should restart per character).
- Shared modules, remotes and shared config: `ReplicatedStorage`.
- Server-only assets: `ServerStorage`. Clients cannot see `ServerScriptService`
  or `ServerStorage`.
- Use client RunContext only in a client-visible location supported by the project. Avoid duplicate execution when templates are cloned into player containers.

## Module layout

```lua
--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config)

export type Item = { id: string, price: number }

local Shop = {}

local function priceFor(item: Item): number
	return math.floor(item.price * Config.PriceMultiplier)
end

function Shop.getPrice(itemId: string): number?
	local item = Config.Items[itemId]
	return if item then priceFor(item) else nil
end

return Shop
```

- Services at the top with `game:GetService`, then requires, then types,
  constants, private functions, the public table, and `return` it.
- One responsibility per module. Modules don't do work at require time
  beyond setup; start loops and connections from an explicit `start`/`init`
  (or `KnitStart`).
- Avoid require cycles; pass dependencies in or split the shared part out.

## Types and style

- Use `--!strict` in new files if the project uses it (otherwise match its
  mode). Annotate function parameters and returns, `export type` shared
  shapes, and use `?` for values that can be nil.
- `local` everything. `camelCase` locals and functions, `PascalCase` modules,
  classes and instances, `UPPER_SNAKE` for true constants, unless the project
  differs.
- Prefer early returns and small functions. Mid-block early returns that
  Lua's grammar rejects must be written `do return end`.
- Use `FindFirstChild` for optional children and handle nil; use
  `WaitForChild` only on the client (or for replicated things that really
  arrive late), always with a clear name.

## Server authority and remotes

- The server owns game state: currency, inventory, damage, cooldowns, and
  positions that decide rewards or outcomes (checkpoints, race results),
  which it validates. The client asks; the server decides.
- Put RemoteEvents/RemoteFunctions in one known folder in
  `ReplicatedStorage` and create them in edit mode or from one server module.
- Validate every argument on the server: type, range, ownership, distance,
  cooldown. Never trust a client-sent price, amount, damage or target.

```lua
buyRemote.OnServerEvent:Connect(function(player: Player, itemId: unknown)
	if typeof(itemId) ~= "string" then return end
	local item = Config.Items[itemId]
	if not item then return end
	if not cooldown:try(player) then return end
	-- Illustrative project API. Check funds, ownership and capacity, then
	-- commit inventory and currency together in one server transaction.
	Data.tryPurchase(player, itemId, item.price)
end)
```

- Rate-limit spammy remotes per player. Return results to the client via a
  reply event or RemoteFunction; never `InvokeClient` (a client can hang the
  server). Use `UnreliableRemoteEvent` only for frequent cosmetic updates.
- Keep data saving on the server through the project's data module (or a
  single `DataStoreService` wrapper with `pcall`, retries and save on
  `PlayerRemoving` and `BindToClose`).

## Vehicles and physics replication

- When you build something a player drives or controls continuously (cars,
  boats, planes), simulate it on that player's client by default: after
  unanchoring its root, the server calls `root:SetNetworkOwner(player)`,
  and the driver's LocalScript steps its physics. Ownership can't be set on
  anchored parts and anchoring drops it, so set it again each time the root
  is unanchored. A vehicle the server steps from remote input makes every
  input wait on the network.
- The server still decides outcomes and validates the movement, with
  tolerances that allow for latency: speed caps, distance moved since the
  last check (no teleports), checkpoints in order. Roblox can't verify
  physics a client owns.
- Don't send input to the server every frame; send changes of state.
- Keep an existing game's design, including a server-authoritative one,
  unless the user asks to change it or it causes the lag they report.

## Replication budget

Server property changes replicate to clients, so the server does not set
replicated properties every frame:
- Not `Lighting.ClockTime`, Atmosphere, Clouds, attributes or Motor6D
  `C0`/`C1` (animate joints with `Transform` on the client). Prefer
  tweens on the client.
- Time of day, weather, ambient traffic and other cosmetic motion run on
  each client from `workspace:GetServerTimeNow()`, so every player sees
  about the same thing without the server sending it.
- Moving things gameplay depends on (platforms, doors, hazards) keep a
  server position: client and server compute the same path from
  `workspace:GetServerTimeNow()`, or the server moves them.
- Static terrain and scenery are made in edit mode. Don't have the server
  generate terrain or scenery continuously around moving players; its
  writes replicate to clients. Endless or purely cosmetic ground can be
  generated on each client (client terrain exists only there). Gameplay
  changes (digging, building, loading a round's map) stay on the server;
  spread large ones over several frames.

## Tags and shared behaviour

- Give many objects the same behaviour with CollectionService tags instead of
  a script inside each one:

```lua
local CollectionService = game:GetService("CollectionService")

local function setup(part: BasePart)
	-- connect behaviour; keep connections so they can be cleaned up
end

for _, inst in CollectionService:GetTagged("KillBrick") do
	setup(inst :: BasePart)
end
CollectionService:GetInstanceAddedSignal("KillBrick"):Connect(function(inst)
	setup(inst :: BasePart)
end)
```

- Handle `GetInstanceRemovedSignal` (and streaming out on the client) by
  disconnecting what `setup` connected.
- Use Attributes (`SetAttribute`, `GetAttributeChangedSignal`) for small
  per-instance config instead of `Value` objects in new code, unless the
  project uses Value objects.

## Cleanup and memory

- Every `:Connect` that can outlive its object needs a disconnect. Store
  connections per owner (a table, or the project's Maid/Trove/Janitor) and
  clean up on `Destroying`, `PlayerRemoving`, character removal or tag
  removal.
- Per-player tables are keyed by `Player` and cleared on `PlayerRemoving`.
- `Destroy()` instances you create and no longer need; `Debris:AddItem` for
  simple timed lifetimes.
- Don't connect inside a loop or a frequently fired event without
  disconnecting.

## task.* and scheduling

- `task.wait`, `task.spawn`, `task.defer`, `task.delay`, never the old
  `wait`, `spawn`, `delay`.
- `task.cancel` works on threads you can cancel, such as a `task.delay`
  handle. Avoid cancelling a running thread. To stop a spawned loop, have it check a flag or
  owner each iteration, or disconnect the event that drives it:

```lua
local running = true
task.spawn(function()
	while running do
		-- work
		task.wait(1)
	end
end)
-- later
running = false
```

- Per-frame work goes on `RunService.Heartbeat` (server or client, each
  frame after physics) or `RunService.RenderStepped`/`BindToRenderStep`
  (client camera and visuals only). Keep it light and disconnect it when done.
- Long loops yield (`task.wait()`) so they don't freeze the server.

## Models and characters

- Use `model:PivotTo(cf)` after checking the pivot and intended offset.
- Get the character through `player.Character or player.CharacterAdded:Wait()`
  and handle `CharacterAdded` again on respawn; `Humanoid` and
  `HumanoidRootPart` via `FindFirstChildOfClass` / `FindFirstChild`.
- Prefer `Humanoid.Died` and `Destroying` over polling health or parents.

## Errors

- `pcall` around anything that can fail outside your control (DataStores,
  MarketplaceService, HttpService, `LoadAsset`), with a useful `warn` and a
  retry or fallback. Don't wrap your own logic in `pcall` to hide bugs.

## Studio Bridge 2.0

A ponte usa o conector autenticado do Studio no computador. Não ponha credenciais, operações de upload ou o diretório de recibos em scripts do jogo. Guarde apenas IDs aprovados na configuração do projeto e valide no servidor o uso dos assets. Trate pending e uncertain sem replicar a chamada de criação. Teste falhas com dados locais, sem criar assets reais por padrão.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
