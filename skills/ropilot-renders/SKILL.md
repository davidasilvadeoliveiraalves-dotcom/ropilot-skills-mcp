---
name: ropilot-renders
description: "Produzir ícones, miniaturas transparentes, imagens de modelos, folhas de contato e texturas de VFX locais com Blender e Studio Bridge."
---

# Renders e efeitos

## Arquivos do Studio Bridge

Chame `studio_bridge.bridge_status` para obter o diretório de trabalho. Os arquivos de entrada devem estar nele. Trabalhe com cópias autorizadas e confiáveis em nomes novos. Cada operação gera uma pasta separada. O Blender em segundo plano lê o arquivo salvo em disco. Para editar a cena aberta, use o MCP `blender` com `get_addon_status`, `get_scene_info`, `execute_blender_code` e `look`. Para salvar uma cópia com bpy, confirme que o nome está livre e use `bpy.ops.wm.save_as_mainfile(filepath=destino, copy=True)`. Preserve a seleção, as coleções e o arquivo ativo. Se precisar editar outro arquivo, prefira uma instância separada em segundo plano.

Para primitivas ou rigs Motor6D do Studio, `studio_snapshot` recebe os nomes do caminho em uma lista a partir de Workspace, ou [] para a seleção em Edit. Execute o Luau de leitura retornado e entregue o JSON resultante como objeto a `studio_to_blend`. A origem é o pivô do modelo. Ele reconstrói blocos, esferas, cilindros, rampas, cantos inclinados e uma árvore Motor6D em repouso. Confira `bounding_proxies` e `skipped_joints`. Se houver juntas externas, selecione o modelo completo. Use um caminho único ou selecione exatamente um objeto em Edit. MeshParts, acessórios e outras formas podem virar volumes aproximados e não incluem as texturas originais. Para fidelidade, use a malha-fonte autorizada. Para recuperar a malha use import_model com um arquivo glTF exportado com autorização.

## Render e inspeção

Use `render_icon` por coleção e frame, com yaw e elevation em graus e pixels de 64 a 2048. A ferramenta enquadra a geometria, configura iluminação temporária e gera um PNG transparente via CPU. Para um lote prove primeiro um item, depois mantenha a direção, tamanho e elevação. Confira `alpha_bounds` e `touches_edge` e ajuste materiais ou pose na cópia quando houver recortes. Se a imagem estiver vazia, confira a visibilidade da coleção no render e o alfa dos materiais. Para vídeos, consulte a duração com times=[] e solicite instantes menores que o fim do vídeo.

Use `vfx_texture` para mapas radiais de partículas (glow, ring, spark, burst) com cor hexadecimal. Monte uma prévia numerada com `contact_sheet` e examine as bordas, o alfa e a leitura em tamanho reduzido. Para efeito em vídeo use `video_frames` e confira tempos de emissão e dissipação. As imagens geradas são arquivos locais.

Para publicar imagens solicitadas, consulte o guia rbx-open-cloud-usage e rbx-permissions no Studio e valide a pasta e o proprietário aprovados. Reuse IDs existentes e confira o resultado antes de ligar ImageLabels. Não repita envios durante a moderação.
## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

## Studio Bridge 2.0

Em modelos detalhados, prefira `import_model` com glTF autorizado e texturas para preservar a silhueta no ícone. Confira `render_icon` em fundo claro e escuro. Imagens PNG ou JPEG entram como Image. Só conecte a URI aprovada a ImageLabels ou texturas depois de verificar a imagem. Se o pedido se limitar aos arquivos, entregue PNGs locais.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
