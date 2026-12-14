---
name: ropilot-ui-design
description: "Criar ou revisar menus, popups e HUDs responsivos no Roblox Studio, reproduzindo a hierarquia visual de referências com componentes nativos."
---

# Interfaces

## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

## Direção visual

Use theme="clean" para uma base neutra. Para simuladores veja `$ropilot-sim-ui`. Estude as dimensões da referência, alinhamentos, pesos tipográficos, espaços, contraste e silhuetas antes de adaptar a base. Reuse cores, módulos, ícones e convenções do projeto. Preserve o mundo em tarefas exclusivas de interface. Ajuste os estados de toque, foco, hover e gamepad. Respeite redução de movimento.

## Construção e revisão

Use `studio_bridge.ui_builder` com name, title, items e theme. A prévia padrão gera código Luau que cria e descarta a árvore isolada. Confira o resultado com `execute_luau`. Para instalar um menu novo quando solicitado, use install=true, revise o código e execute em Edit. O menu inclui ações de fechar, abrir e selecionar. O atributo `SelectedItem` indica a opção atual. Para receber todos os cliques, inclusive na mesma opção, conecte `gui.ItemActivated.Event` no cliente. O evento local entrega o nome e a ordem do botão. Valide a ação no servidor antes de conceder itens ou cobrar valores. O menu não efetua compras nem concede itens sozinho.

Adapte os componentes nativos ao jogo. Para telas existentes, altere apenas o trecho pedido, sem instalar outro menu. Priorize a arte do usuário e IDs verificados do projeto. Para ícones 3D use `$ropilot-renders`. Para arte nova use a ferramenta de geração de imagens disponível no Codex, quando apropriado. Só envie com autorização. Nunca invente IDs ou substitua o sistema de economia.

Em Play no Client, use `studio_bridge.ui_audit` com o caminho real, por exemplo ["Players","Nome","PlayerGui","Loja"]. Execute o código retornado quando o layout estiver pronto, verifique recortes, TextFits, áreas de toque, elementos ocultos e rolagem. Veja a tela com `screen_capture` e confira em celular e desktop. O relatório inclui o próprio botão raiz, se aplicável. Confira a rolagem até o fim e teste cliques repetidos. Inspecione sobreposições e rotação visualmente. Teste os botões com `user_mouse_input` e siga o guia de testes da skill `$ropilot-scripting`.

## Layout essentials

- Scale for panels and regions, offset for strokes and padding. Keep shapes
  with `UIAspectRatioConstraint`. Centre with
  `AnchorPoint = Vector2.new(0.5, 0.5)` at `UDim2.fromScale(0.5, 0.5)`; pin to
  corners with AnchorPoint `(1, 0)`, `(0, 1)` and so on.
- A layout object positions its parent's direct GuiObject children, so their
  `Position` does nothing. Put decorations, headers and backgrounds outside
  the layout container; keep only intended cells/rows inside it. `UIGridLayout` with scale `CellSize` keeps cells square only
  with a `UIAspectRatioConstraint` inside each cell.
- `ScrollingFrame`: `AutomaticCanvasSize` on the scroll axis with
  `CanvasSize = UDim2.new()`, layout inside, padding so the bar doesn't cover
  content.
- `TextScaled` text needs a `UITextSizeConstraint`. Use
  `TextWrapped` for multi-line text.
- One ScreenGui per layer (HUD, Shop, Popups) with `ResetOnSpawn = false`;
  order with `DisplayOrder`. Open/close by toggling `Visible` or `Enabled`.


1. Compare side by side with the reference when supplied: window size and
   position, header height, rows/columns, surface opacity, outline weight,
   font scale, art silhouette, spacing and controls. Without one, compare
   against the chosen genre/theme. Fix the biggest visual gap first. Can a
   player spot the main action at phone size?
2. Repair that region in the existing code and screenshot again. Preserve
   correct regions and asset ids; do not regenerate the entire screen to fix
   one card. Repeat until no material mismatch remains, or report the exact
   remaining gap and blocker. Do not call missing or unmoderated art complete.

## Studio Bridge 2.0

Para arte de UI, prefira IDs já aprovados. Confira margem, transparência e resolução do PNG com `render_icon` e `contact_sheet` quando aplicáveis. Use a URI da imagem aprovada em ImageLabel ou ImageButton. Verifique o estado carregado no cliente e os recortes com `ui_audit`. Se a moderação estiver pendente, preserve o recurso existente e informe o estado.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
