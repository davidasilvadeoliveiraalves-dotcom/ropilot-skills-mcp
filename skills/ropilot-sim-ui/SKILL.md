---
name: ropilot-sim-ui
description: "Criar lojas, inventários, recompensas diárias e menus de simuladores, pets ou tycoons usando componentes nativos do Roblox Studio."
---

# Menus de simulador

## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

Use theme="simulator". Comece pelo menu nativo abaixo e adapte as células ao objetivo. Para loja, combine imagem, nome e preço retornado pelo sistema real. Para recompensas, diferencie dias bloqueados, resgatados e disponíveis. Para inventário, separe a grade de rolagem do painel de detalhes. Para códigos, use TextBox e valide no servidor. Preserve a identidade do jogo.

## Construção e revisão

Use `studio_bridge.ui_builder` com name, title, items e theme. A prévia padrão gera código Luau que cria e descarta a árvore isolada. Confira o resultado com `execute_luau`. Para instalar um menu novo quando solicitado, use install=true, revise o código e execute em Edit. O menu inclui ações de fechar, abrir e selecionar. O atributo `SelectedItem` indica a opção atual. Para receber todos os cliques, inclusive na mesma opção, conecte `gui.ItemActivated.Event` no cliente. O evento local entrega o nome e a ordem do botão. Valide a ação no servidor antes de conceder itens ou cobrar valores. O menu não efetua compras nem concede itens sozinho.

Adapte os componentes nativos ao jogo. Para telas existentes, altere apenas o trecho pedido, sem instalar outro menu. Priorize a arte do usuário e IDs verificados do projeto. Para ícones 3D use `$ropilot-renders`. Para arte nova use a ferramenta de geração de imagens disponível no Codex, quando apropriado. Só envie com autorização. Nunca invente IDs ou substitua o sistema de economia.

Em Play no Client, use `studio_bridge.ui_audit` com o caminho real, por exemplo ["Players","Nome","PlayerGui","Loja"]. Execute o código retornado quando o layout estiver pronto, verifique recortes, TextFits, áreas de toque, elementos ocultos e rolagem. Veja a tela com `screen_capture` e confira em celular e desktop. O relatório inclui o próprio botão raiz, se aplicável. Confira a rolagem até o fim e teste cliques repetidos. Inspecione sobreposições e rotação visualmente. Teste os botões com `user_mouse_input` e siga o guia de testes da skill `$ropilot-scripting`.

## Referência de estilo

As sugestões abaixo são opcionais. Adapte ao espaço e à referência, mantendo áreas de toque de pelo menos 44 px. Créditos do material de referência em [LICENSE.md](references/LICENSE.md).

## The look (what makes it read as a top simulator)

- Window: slate canvas #3B5866 at BackgroundTransparency 0.3, so the game
  world shows through the body slightly; 4 px corners, 3.5 px #181E22
  outline (the UIStroke stays opaque). Set BackgroundTransparency explicitly. Only the big window/panel body is see-through: the header,
  cards, tiles, recessed wells, buttons, price pills, inputs, text and every
  outline stay opaque.
- Header: saturated two-colour vertical gradient by menu (Shop magenta to
  crimson, Codes cyan, Rebirth purple, Daily lime, Settings silver), a faded
  checkerboard texture, a 2 px light top line, a two-tier divider (3 px dark
  accent over 3 px black), a left-aligned 38 px GothamBlack title and the
  square 3D red close button on the right.
- Typography: GothamBlack everywhere, white, with a black UIStroke of
  2-3.5 px. Titles 38, buttons 22-26, card titles 22-24, small text 13-15.
- Cards: bold diagonal gradient, 2.8 px black outline, a 1.4 px pastel
  inner rim, faded checkerboard, and a rotating sunburst behind the art.
  Recessed wells (#1A2C34) hold lists and inputs.
- Buttons: raised buttons: gradient face, 3 px darker bevel at the
  bottom, a pastel inner rim, faded checkerboard, outlined label. State
  colours: Buy/Claim lime, Claimed/disabled silver, Locked red, Skip gold,
  feature pink, Off grey. Prices go in a lime button with the Robux icon.
- Motion: everything clickable is centre-anchored with a `ButtonScale`
  UIScale: hover 1.06, press 0.94, Back-out release. Windows pop in from 0.72
  scale. Sunbursts spin at 20 degrees/s while the window is visible.

## Studio Bridge 2.0

Para miniaturas de pets ou itens, preserve modelos autorizados com `import_model` e use `render_icon` em enquadramento consistente. Examine o lote com `contact_sheet`, reuse ícones aprovados e faça um plano por imagem necessária. O botão deve continuar legível durante a moderação. Conecte o ID aprovado ao item pelo identificador de catálogo e valide rolagem, toque repetido e fechamento.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
