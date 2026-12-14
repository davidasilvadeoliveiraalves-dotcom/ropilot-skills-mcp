# Verificação no Studio

Registre a ação, o resultado esperado e os caminhos reais. Com o MCP Roblox Studio, verifique a instância e o estado atual. Se o usuário já estiver jogando, preserve a sessão. Para testes solicitados, use um ambiente isolado sem transações reais ou escrita persistente. Não limpe dados do jogador.

1. Inicie com `start_stop_play` e `is_start=true` apenas em Edit e confira o novo estado.
2. Consulte `execute_luau` nos contextos Client e Server separadamente. Reproduza as ações com `user_keyboard_input` ou `user_mouse_input`, confira mudanças no estado autoritativo e compare as capturas.
3. Revise `get_console_output`. Mesmo em caso de erro, finalize apenas o teste iniciado por você com `is_start=false` e confirme o retorno a Edit.
4. Informe resultados observados, falhas e testes não realizados. Não publique nem salve o jogo para executar um teste.
