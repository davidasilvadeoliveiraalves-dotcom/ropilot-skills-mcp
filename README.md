# RoPilot Skills + MCP

**Crie no Roblox Studio. Modele, anime e renderize no Blender. Use as mesmas sete skills no Google Antigravity e no Codex.**

Este projeto comunitário independente adapta, em sete skills para Antigravity e Codex, fluxos de trabalho de criação de jogos Roblox inspirados no Ropilot AI. As skills guiam o agente em tarefas de Luau, construção, modelagem, animação, render e interface. [Site do Ropilot AI](https://ropilot.ai/)

[Instalação](#instalação-no-windows) · [Antigravity](#google-antigravity) · [Codex](#codex) · [Catálogo](#catálogo-de-skills) · [Primeiro uso](#primeiro-uso)

## O que vem no pacote

| Componente | Para que serve |
| --- | --- |
| **7 skills RoPilot** | Guiam tarefas de construção, Luau, modelagem, animação, render e UI. |
| **Studio Bridge 2.0** | Servidor MCP incluído no repositório. Processa arquivos locais, roda Blender em segundo plano e gera prévias, relatórios e exportações. |
| **Roblox Studio MCP** | Conector fornecido pelo Roblox Studio. Trabalha com o place aberto e oferece ferramentas para inspecionar, editar e testar. |
| **MCP for Blender** | Conector e add-on externos para consultar ou editar a cena aberta no Blender. |

O código do [Studio Bridge](mcp/studio_bridge/) acompanha as skills. Os servidores `Roblox_Studio` e `blender` são fornecidos pelo Roblox Studio e pelo projeto MCP for Blender, respectivamente. As entradas dos três estão nos modelos de configuração do [Antigravity](mcp/mcp_config.antigravity.example.json) e do [Codex](mcp/config.example.toml).

## Instalação no Windows

Para começar com Luau e construção, instale o **Roblox Studio** e escolha um dos clientes abaixo. Para usar o **Studio Bridge**, instale também **Python 3.12** e, para as operações 3D, **Blender**. O conector da cena aberta requer **uv** e o add-on **MCP for Blender**.

```powershell
git clone https://github.com/davidasilvadeoliveiraalves-dotcom/ropilot-skills-mcp.git
cd ropilot-skills-mcp
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\mcp\studio_bridge\requirements.txt
```

No **Roblox Studio**, abra o Assistant, vá a **⋯ → Manage MCP Servers** e ative **Enable Studio as MCP server**. O **Quick connect** também oferece conexão direta com o Antigravity quando detecta a instalação. Se já usou essa opção, aproveite a entrada de Roblox existente ao importar a configuração. [Documentação do Roblox Studio MCP](https://create.roblox.com/docs/pt-br/studio/mcp)

Para conectar o **Blender aberto**, execute `uvx mcp-for-blender install-addon`, habilite o add-on nas preferências e inicie o servidor na aba **MCP for Blender** da barra lateral da viewport (`N`). O Studio Bridge também consegue iniciar o Blender em segundo plano para operações com arquivos salvos. [Instalação do MCP for Blender](https://github.com/ahujasid/mcp-for-blender#quickstart)

### Google Antigravity

1. Abra a pasta clonada como workspace. O [manifesto incluído](.agents/skills.json) registra as sete skills a partir da pasta `skills/`. Em versões que oferecem comandos de skill, você pode chamá-las diretamente, por exemplo com `/ropilot-scripting`. [Descoberta de skills no Antigravity](https://antigravity.google/docs/customization-discovery/#discovery-manifests)
2. Use o [modelo JSON de MCP](mcp/mcp_config.antigravity.example.json) para criar `.agents/mcp_config.json` no workspace. Para disponibilizar os conectores em todos os projetos, use `~/.gemini/config/mcp_config.json`. Se o arquivo escolhido já existir, adicione as entradas desejadas ao objeto `mcpServers` existente.
3. Na entrada `studio_bridge`, aponte `command` para o `.venv\Scripts\python.exe` da sua cópia e o último item de `args` para `mcp\studio_bridge\server.py`. Use caminhos absolutos e duplique as contrabarras dentro de strings JSON. Inclua apenas os conectores que você instalou.
4. Recarregue o Antigravity e confira a conexão em **Customizations → Installed → MCP Servers** no App, no gerenciador de MCP da IDE ou com `/mcp` na CLI. [Configuração de MCP no Antigravity](https://antigravity.google/docs/mcp/)

Para carregar as skills em outro workspace, adicione a pasta `skills` desta cópia por caminho absoluto em `.agents/skills.json` do seu projeto ou no manifesto global `~/.gemini/config/skills.json`. O formato é `{"entries":[{"path":"C:/Projetos/ropilot-skills-mcp/skills"}]}`.

### Codex

Copie as skills para `%USERPROFILE%\.codex\skills`. O comando abaixo instala as que ainda estão ausentes.

```powershell
$skills = Join-Path $env:USERPROFILE '.codex\skills'
New-Item -ItemType Directory -Path $skills -Force | Out-Null
Get-ChildItem -LiteralPath .\skills -Directory | ForEach-Object {
    $destino = Join-Path $skills $_.Name
    if (Test-Path -LiteralPath $destino) {
        Write-Warning "Skill existente em $destino. Compare as versões antes de atualizar."
    } else {
        Copy-Item -LiteralPath $_.FullName -Destination $destino -Recurse
    }
}
```

Adicione as entradas desejadas do [modelo TOML](mcp/config.example.toml) ao `%USERPROFILE%\.codex\config.toml`. Ajuste os dois caminhos de `studio_bridge` para a sua cópia e reinicie o Codex.

## Catálogo de skills

| Skill | Quando usar |
| --- | --- |
| [`ropilot-building`](skills/ropilot-building/SKILL.md) | Construir cenários, organizar peças e revisar a montagem no Studio. |
| [`ropilot-scripting`](skills/ropilot-scripting/SKILL.md) | Escrever e revisar Luau, depurar erros e conduzir playtests. |
| [`ropilot-modeling`](skills/ropilot-modeling/SKILL.md) | Modelar, auditar geometria e transferir malhas entre Blender e Studio. |
| [`ropilot-animation`](skills/ropilot-animation/SKILL.md) | Trabalhar com rigs, clipes e sequências de animação. |
| [`ropilot-renders`](skills/ropilot-renders/SKILL.md) | Renderizar ícones, extrair quadros e comparar imagens. |
| [`ropilot-ui-design`](skills/ropilot-ui-design/SKILL.md) | Planejar menus, criar prévias e revisar layout e escalas. |
| [`ropilot-sim-ui`](skills/ropilot-sim-ui/SKILL.md) | Montar e revisar interfaces para simuladores no Roblox. |

## Primeiro uso

| Confira | Como verificar |
| --- | --- |
| **Roblox Studio** | Peça `Roblox_Studio.list_roblox_studios` e confira o nome e o ID do place. |
| **Studio Bridge** | Peça `studio_bridge.bridge_status` e confira a pasta de trabalho e o executável do Blender detectado. |
| **Blender aberto** | Com o add-on ativo, peça `blender.get_scene_info` para inspecionar a cena. |

Experimente um pedido no chat do cliente:

> Use a skill ropilot-scripting para inspecionar o place aberto, identificar onde o inventário é implementado e descrever como testá-lo em Play.

> Use a skill ropilot-renders e o Studio Bridge para gerar um ícone PNG transparente do arquivo item.blend. Confira primeiro se ele está na pasta de trabalho do Bridge.

Se uma ferramenta não aparecer, confira o servidor no gerenciador de MCP e teste o caminho do executável. Se o Bridge não encontrar o Blender, defina `STUDIO_BRIDGE_BLENDER` no ambiente do servidor. A variável `STUDIO_BRIDGE_DIR` permite escolher a pasta de entrada e saída. [Guia do Studio Bridge](mcp/studio_bridge/README.md)

### Origem, marcas e licenças

O projeto é independente de Ropilot AI e da Roblox Corporation. Os nomes de produtos identificam a referência e as integrações. As marcas pertencem aos respectivos titulares.

A atribuição indica a origem do material. Para copiar, adaptar ou redistribuir conteúdo de terceiros, verifique a licença aplicável ou obtenha autorização do titular. [Termos do Ropilot AI](https://ropilot.ai/terms) · [Licenciamento de repositórios no GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository)

A skill de UI para simuladores inclui a [atribuição e licença MIT de Check-UI Clean Roblox](skills/ropilot-sim-ui/references/LICENSE.md).
