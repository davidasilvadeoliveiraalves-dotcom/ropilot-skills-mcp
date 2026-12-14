---
name: ropilot-animation
description: "Animar personagens R6, R15 e rigs personalizados no Blender. Converter rigs Motor6D compatíveis em KeyframeSequence local no Roblox Studio."
---

# Animação

## Arquivos do Studio Bridge

Chame `studio_bridge.bridge_status` para obter o diretório de trabalho. Os arquivos de entrada devem estar nele. Trabalhe com cópias autorizadas e confiáveis em nomes novos. Cada operação gera uma pasta separada. O Blender em segundo plano lê o arquivo salvo em disco. Para editar a cena aberta, use o MCP `blender` com `get_addon_status`, `get_scene_info`, `execute_blender_code` e `look`. Para salvar uma cópia com bpy, confirme que o nome está livre e use `bpy.ops.wm.save_as_mainfile(filepath=destino, copy=True)`. Preserve a seleção, as coleções e o arquivo ativo. Se precisar editar outro arquivo, prefira uma instância separada em segundo plano.

Para primitivas ou rigs Motor6D do Studio, `studio_snapshot` recebe os nomes do caminho em uma lista a partir de Workspace, ou [] para a seleção em Edit. Execute o Luau de leitura retornado e entregue o JSON resultante como objeto a `studio_to_blend`. A origem é o pivô do modelo. Ele reconstrói blocos, esferas, cilindros, rampas, cantos inclinados e uma árvore Motor6D em repouso. Confira `bounding_proxies` e `skipped_joints`. Se houver juntas externas, selecione o modelo completo. Use um caminho único ou selecione exatamente um objeto em Edit. MeshParts, acessórios e outras formas podem virar volumes aproximados e não incluem as texturas originais. Para fidelidade, use a malha-fonte autorizada. Para recuperar a malha use import_model com um arquivo glTF exportado com autorização.

## Fluxo de poses

Identifique R6, R15 ou rig próprio. Para uma referência em vídeo, use `video_frames` com times=[] para metadados e depois com até 16 instantes em segundos. Marque contato, passagem e ápice. Confira ângulos, peso e pés em cada pose.

1. Para a ponte de poses use um modelo com nomes exclusivos e uma árvore Motor6D conectada. Confira a raiz, C0 e C1. A armadura StudioRig usa eixos locais das juntas e os nomes das partes filhas. Anime os ossos em Pose Mode, sem escala nem movimento do objeto armadura. Mantenha continuidade dos quaternions e extremos idênticos para loops. Faça bake de constraints e transfira movimentos da armadura para os ossos antes de amostrar. Confira se a primeira chave está no instante zero e se todas as juntas estão presentes. Para GLB animado use rigged=true, confira a lista armatures e reproduza a ação após exportar.
2. Salve uma cópia animada. Confira quadros com `render_icon` e chame `sample_animation` com start, end e step em frames. O JSON contém translações locais e quaternions XYZW. Revise duração, ossos e poses. Divida clipes longos ou reduza amostras se necessário.
3. `animation_sequence` lê o JSON e retorna Luau. Por padrão cria e destrói a sequência de teste sem inseri-la. Execute-o em Edit. Para armazenar uma sequência solicitada use install=true e nome livre em ServerStorage. Isso não gera um AnimationId. Confirme a reprodução no rig antes de sugerir publicação.
4. Para animação de malhas com Bones, rig não suportado ou arquivo externo, use o pipeline FBX rigged do Blender e o importador de animações do Studio. Confirme autorização antes de publicar. Nunca deduza um ID.
 
## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

## Studio Bridge 2.0

Para gerar o arquivo de publicação, use `animation_export` com o mesmo clip, name e loop usados em `animation_sequence`. Valide o movimento e a hierarquia no rig de destino. O .rbxmx contém uma KeyframeSequence, e a extensão é reservada para Animation nesta ponte. XML externo pode ser recusado. Para rigs incompatíveis use o editor de animação do Studio. Após aprovação, confira o AnimationId, a duração e o número de quadros e teste em um Animator do rig correto.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
