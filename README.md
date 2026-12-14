# RoPilot Skills e MCP

Sete skills para Codex que trabalham com Roblox Studio, Blender e o Studio Bridge 2.0.

| Skill | Uso |
| --- | --- |
| [ropilot-animation](skills/ropilot-animation/SKILL.md) | Rigs, clipes e animação |
| [ropilot-building](skills/ropilot-building/SKILL.md) | Construção no Roblox Studio |
| [ropilot-modeling](skills/ropilot-modeling/SKILL.md) | Modelagem e transferência de malhas |
| [ropilot-renders](skills/ropilot-renders/SKILL.md) | Renderização, ícones e prévias |
| [ropilot-scripting](skills/ropilot-scripting/SKILL.md) | Luau, depuração e testes |
| [ropilot-sim-ui](skills/ropilot-sim-ui/SKILL.md) | Interfaces de simuladores |
| [ropilot-ui-design](skills/ropilot-ui-design/SKILL.md) | Layout, componentes e revisão de interfaces |

## Instalação no Windows

Clone o repositório e execute os comandos abaixo na raiz da cópia. Use Python 3.12, Roblox Studio, Blender e `uv`. O pacote `imageio-ffmpeg` fornece o FFmpeg para as ferramentas de vídeo.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\mcp\studio_bridge\requirements.txt

$skills = Join-Path $env:USERPROFILE '.codex\skills'
New-Item -ItemType Directory -Path $skills -Force | Out-Null
Get-ChildItem -LiteralPath .\skills -Directory | ForEach-Object {
    $target = Join-Path $skills $_.Name
    if (Test-Path -LiteralPath $target) {
        Write-Warning "Skill existente em $target. Compare as duas versões antes de atualizar."
    } else {
        Copy-Item -LiteralPath $_.FullName -Destination $target -Recurse
    }
}
```

Use [config.example.toml](mcp/config.example.toml) como modelo para as entradas correspondentes em `%USERPROFILE%\.codex\config.toml`. Troque os dois caminhos de exemplo do `studio_bridge` pelos caminhos absolutos da sua cópia. O Roblox Studio fornece o inicializador `%LOCALAPPDATA%\Roblox\mcp.bat`. O conector `blender` usa o pacote externo `mcp-for-blender` e requer o add-on correspondente ativo no Blender para trabalhar com a cena aberta.

Reinicie o Codex. Chame `studio_bridge.bridge_status` para verificar o diretório de trabalho e o Blender detectado, e `Roblox_Studio.list_roblox_studios` para conferir a sessão do Studio. Se o Blender estiver em outro local, configure `STUDIO_BRIDGE_BLENDER` conforme o exemplo. Veja o [guia do Studio Bridge](mcp/studio_bridge/README.md) para detalhes sobre as ferramentas e testes.

A atribuição de Check-UI acompanha a [skill ropilot-sim-ui](skills/ropilot-sim-ui/references/LICENSE.md).
