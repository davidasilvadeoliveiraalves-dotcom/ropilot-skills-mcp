# Studio Bridge 2.0

Servidor MCP local por stdio. O servidor usa a instalação do Blender em segundo plano e FFmpeg local. Não precisa de conta no RoPilot. Para usar o editor aberto, combine as instruções das sete skills com os conectores Roblox_Studio e blender do Codex.

## Malhas e animações

A versão 2.0 expõe 21 ferramentas. Para geometrias detalhadas, use a exportação glTF do Studio em seleções que você tem permissão de exportar. A operação de exportação no Studio pode exigir interação com a janela de arquivos. Preserve o .bin e as imagens junto do .gltf. Os arquivos locais devem estar na pasta indicada por bridge_status. import_model abre .glb ou .gltf no Blender isolado e empacota as texturas no novo .blend. Não busca URLs. Confira o relatório import.json, as contagens de triângulos, UVs, vértices com pesos, materiais e esqueletos. A exportação do Studio pode deixar de fora animações e acessórios.

mesh_preview gera Luau para uma prévia estática de até 5.000 vértices, 2.000 triângulos e 96 KB de código. Revise antes de executar. Em Edit a operação testa e destrói a malha. No cliente em Play a visualização dura 8 segundos. Materiais são aproximados. A disponibilidade depende das permissões do EditableMesh.

animation_export converte um clipe do sample_animation para .rbxmx com uma KeyframeSequence. Confira os movimentos e o rig antes da publicação. Arquivos externos podem ser recusados pelo Roblox. O editor do Studio permite validar ou regravar sequências.

## Publicação no Windows

Use o Studio em Edit, com o local de destino aberto e o inicializador oficial de MCP em %LOCALAPPDATA%\\Roblox\\mcp.bat. O Studio gerencia a autenticação, os escopos asset:read e asset:write e a pasta de upload. Não forneça chaves. A configuração de upload não pode ser consultada pela ponte. Trabalhe diretamente em uma pasta aprovada. Não transfira arquivos de outra pasta para contornar uma restrição.

1. asset_plan recebe file, name, place_id, creator_type (User ou Group) e creator_id. Verifique os dados do dono e o resultado. Aceita modelos GLB com recursos embutidos ou FBX binário, imagens PNG/JPEG, animações RBXM/RBXMX. Use até 20 MB por arquivo. As verificações locais não garantem aceitação do conteúdo pelo Roblox.
2. A publicação cria assets permanentes. Depois de confirmação explícita para a tarefa, asset_publish recebe os mesmos parâmetros, plan_id e confirmed=true. A ferramenta verifica o hash, destino, usuário e permissões, pede custo zero e registra o recibo antes do POST. Não publica o jogo e não lista o item para venda.
3. Guarde receipt. Consulte asset_status(receipt, wait_seconds) para acompanhar a operação e moderação. O limite por consulta é 75 segundos. O histórico local em .bridge-receipts evita reenvios por arquivo e proprietário. Para falha incerta, confira o Creator Dashboard antes de qualquer ação. A consulta de status não cria outro asset. Se a pasta foi bloqueada, a ferramenta permite nova tentativa explícita depois da aprovação.
4. Após aprovação, asset_insert(receipt, confirmed=true) usa o conector oficial para inserir uma vez no local original. Para modelos passe position=[x,y,z] para definir o centro da base. Sem esse argumento, confira a posição automática. A inserção retorna o identificador e os dados de verificação. Modelos vão para Workspace e imagens ou animações para ReplicatedStorage. Confira o resultado visualmente, inclusive escala, colisões e materiais. O registro .insert impede duplicar a operação. Se já removeu a cópia, use o ID aprovado para inserir novamente pelo Studio.

## Ferramentas locais

1. Consulte bridge_status para localizar o diretório de trabalho (por padrão ~/StudioBridge). Use apenas arquivos locais confiáveis. Cada chamada grava em uma pasta nova e mantém o material anterior.
2. studio_snapshot gera Luau para leitura de um Model ou BasePart. Passe a saída JSON como objeto a studio_to_blend. Para blocos, elipsoides, cilindros, rampas e cantos inclinados a geometria é reconstruída. MeshParts e outras formas complexas usam caixas aproximadas. Dados de texturas, acessórios, scripts, constraints e malhas originais não acompanham a cópia.
   O retorno por blend_to_studio é uma cópia estática de peças nativas capturadas nas versões 1.1 e 2.0. Conserve a geometria e as propriedades personalizadas das peças. Posição, rotação, escala positiva, nome e cor sólida podem ser editados. Informe o frame da pose. Revise a prévia antes de instalar em Edit. install=true cria um Model novo com peças ancoradas no pivô de origem. O modelo não contém scripts nem juntas. Verifique se o espaço está livre. Para outras malhas, utilize GLB ou FBX.
3. inspect_blend gera audit.json. Confira normais, UV, bordas e contagem de triângulos. A distância entre caixas é heurística. render_icon gera PNG transparente. export_model grava GLB ou FBX. Não há envio automático.
4. Para um rig Motor6D em árvore com nomes únicos, anime a armadura StudioRig gerada em studio_to_blend, preserve os nomes e salve uma cópia. sample_animation gera um clipe JSON. animation_sequence prepara código para uma KeyframeSequence no Studio. Não gera AnimationId. Malhas deformáveis e rigs de terceiros exigem outro fluxo.
   As chaves devem começar no instante zero. Transfira o movimento do objeto armadura para os ossos e aplique as constraints antes de amostrar. Verifique armatures ao exportar com rigged=true.
5. ui_builder prepara Luau com menu, rolagem, seleção e controles. Teste em memória por padrão. install=true gera código de criação em Edit. Revise antes da execução. ui_audit verifica dimensões, texto e recortes em ancestrais. SelectedItem informa a escolha atual. O sinal local ItemActivated.Event entrega nome e ordem em cada ativação, inclusive cliques repetidos.
6. Use vfx_texture para PNGs de partículas, contact_sheet para comparar imagens e video_frames para ler metadados e extrair quadros. Passe times=[] para obter a duração. Informe até 16 tempos em segundos anteriores ao término. Vídeos com duração desconhecida usam busca direta e podem retornar o quadro seguinte.

Os nomes ropilot-* são atalhos históricos. A ativação das skills usa o Studio Bridge, Roblox Studio e Blender. As demais ferramentas, incluindo IA para ilustrações e publicação no Open Cloud, dependem dos conectores próprios e das respectivas permissões.

## Diagnóstico

O script test_bridge.py usa um cliente MCP por stdio, cria uma subpasta bridge-qa-* no diretório de execução e só trabalha com arquivos de teste. Na raiz do repositório, execute `.\.venv\Scripts\python.exe -B .\mcp\studio_bridge\test_bridge.py`. Se o Blender mudar de pasta, indique o executável em STUDIO_BRIDGE_BLENDER. Para escolher outra pasta local de entrada e saída use STUDIO_BRIDGE_DIR. Pastas de upload dependem de aprovação separada no Studio.

Os testes locais estão em test_bridge.py, test_mesh.py, test_preview.py, test_clip.py e test_publish.py.
