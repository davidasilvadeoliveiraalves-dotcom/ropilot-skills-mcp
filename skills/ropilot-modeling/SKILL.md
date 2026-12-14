---
name: ropilot-modeling
description: "Modelar, inspecionar e exportar objetos no Blender para o Roblox com Studio Bridge. Usar para malhas, texturas e integração GLB ou FBX."
---

# Modelagem 3D

## Arquivos do Studio Bridge

Chame `studio_bridge.bridge_status` para obter o diretório de trabalho. Os arquivos de entrada devem estar nele. Trabalhe com cópias autorizadas e confiáveis em nomes novos. Cada operação gera uma pasta separada. O Blender em segundo plano lê o arquivo salvo em disco. Para editar a cena aberta, use o MCP `blender` com `get_addon_status`, `get_scene_info`, `execute_blender_code` e `look`. Para salvar uma cópia com bpy, confirme que o nome está livre e use `bpy.ops.wm.save_as_mainfile(filepath=destino, copy=True)`. Preserve a seleção, as coleções e o arquivo ativo. Se precisar editar outro arquivo, prefira uma instância separada em segundo plano.

Para primitivas ou rigs Motor6D do Studio, `studio_snapshot` recebe os nomes do caminho em uma lista a partir de Workspace, ou [] para a seleção em Edit. Execute o Luau de leitura retornado e entregue o JSON resultante como objeto a `studio_to_blend`. A origem é o pivô do modelo. Ele reconstrói blocos, esferas, cilindros, rampas, cantos inclinados e uma árvore Motor6D em repouso. Confira `bounding_proxies` e `skipped_joints`. Se houver juntas externas, selecione o modelo completo. Use um caminho único ou selecione exatamente um objeto em Edit. MeshParts, acessórios e outras formas podem virar volumes aproximados e não incluem as texturas originais. Para fidelidade, use a malha-fonte autorizada. Para recuperar a malha use import_model com um arquivo glTF exportado com autorização.

## Modelagem e entrega

1. Defina escala, dimensões e pivô pela referência do jogo. No Blender use Z para cima e documente a frente. Agrupe cada asset numa coleção. Compare silhueta, proporções, junções, folgas e detalhes em vistas opostas antes de texturizar.
2. Confira normais, UVs e materiais. Faça bake de efeitos procedurais que o formato de destino não preserva. Use `inspect_blend` na coleção e leia audit.json para todas as malhas. O limite de triângulos é parâmetro de revisão. Folgas são estimativas entre caixas alinhadas aos eixos dos primeiros 500 objetos. Examine peças internas e interseções visualmente.
3. Use `render_icon` com duas rotações e `contact_sheet` para inspeção. Exporte com `export_model`, priorizando GLB com texturas ou FBX. Para rig marque rigged=true e confirme a inclusão da armadura. Não substitua o original.
4. Para devolver peças nativas capturadas pelo Studio Bridge 1.1 ou 2.0, use `blend_to_studio` com a cópia salva e o frame desejado. Confira o Luau em prévia isolada, o pivô original e a ocupação do local. Só use install=true para criar uma cópia estática ancorada quando solicitado. A ferramenta rejeita proxies, modificadores e geometria alterada. Ela não recria scripts nem as juntas.
5. Para inserir malhas no jogo consulte os guias rbx-import-asset, rbx-open-cloud-usage e rbx-permissions. Use apenas pasta aprovada e autorização para criação de assets no Open Cloud. Nunca contorne permissões. Confira escala, orientação, materiais, física e posição com captura no Studio após a importação. Sem autorização, entregue os arquivos locais.
 
## Roblox Studio

Use o MCP `Roblox_Studio`. Comece por `list_roblox_studios`, confira o destino e use o mesmo `studio_id`. Consulte `list_roblox_skills`, `get_roblox_skill` para os guias aplicáveis e `get_best_practices` antes de planejar sistemas ou escrever Luau. Verifique `get_studio_state`. Alterações persistentes usam Edit. Respeite sessões de teste do usuário. Use `search_game_tree` e `inspect_instance` para confirmar caminhos. Revise o Luau antes de passá-lo a `execute_luau` no contexto apropriado. Não publique assets nem o jogo por conta própria.

## Studio Bridge 2.0

Para uma malha complexa, exporte a seleção autorizada como glTF no Studio. Se a exportação exigir a janela do Studio, explique a etapa e a pasta. Use `import_model` com .glb ou .gltf e mantenha .bin e texturas no diretório do modelo ou em subpastas. Compare gltf, imported, warnings, UVs, cores, juntas, pesos e materiais. A exportação glTF do Studio pode não incluir animações. Use `mesh_preview` para verificar uma coleção avaliada pequena via EditableMesh. A prévia é descartada em Edit e temporária no cliente. Para texturas e rigs, exporte GLB com imagens embutidas, examine gltf e valide as dimensões no Studio.

Use `studio_bridge.bridge_status` para localizar os arquivos. Para publicação solicitada, consulte no MCP Roblox Studio os guias rbx-open-cloud-usage, rbx-permissions e, para modelos, rbx-import-asset. Em Edit confira place_id, proprietário User ou Group e diretório aprovado. Use `asset_plan` com file, name, place_id, creator_type e creator_id. Confira tamanho, tipo e previous. O envio é permanente. Obtenha confirmação explícita para os arquivos e proprietário desta tarefa. Com autorização, passe os mesmos parâmetros, plan_id e confirmed=true a `asset_publish`. Consulte `asset_status` com receipt. Nunca reenvie uma operação pendente ou incerta. Use `asset_insert` apenas quando solicitado e confira o destino e o resultado no Studio. Não salve nem publique a experiência por conta própria.
