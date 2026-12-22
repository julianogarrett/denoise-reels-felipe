# Aprendizado da decupagem

O que o Juliano decidiu e corrigiu. Vale mais que o resto da skill. Regra nova de conteúdo vai também no perfil; regra técnica, em `tecnica.md`.

## 10/12/2026: Felipe Reels sem meta de duração
- O tamanho é o que o conteúdo pedir ("tanto faz o tamanho"). Retakes e repetição continuam saindo; não corte conteúdo para caber em 55–140 s. Gravado em `perfis/felipe-reels.md`.

## 21/11/2026: a decupagem virou skill própria
- Saiu da `reels-felipe` para ser usada por todo cliente. O script é o mesmo (atalho no lugar antigo) e dá resultado idêntico em 30 fps.
- **Regra geral:** tirar os retakes e deixar todo o conteúdo. Ele assiste, ajusta, e a skill aprende com o ajuste.
- **Sem aprovar texto antes:** entrega direto na timeline, numa sequência nova.
- **Vídeo só com bruto:** decupar é a primeira etapa, sem esperar pedido.
- Felipe (Reels) "já sai bom".
- O fps agora vem do bruto (`info.json`) e aceita 23,976.

## 04/11/2026: decupagem pela skill (Hacksmith, Red Bull, Cleo Abram, F1, Huberman)
- **Respiro não entra, o corte é em cima da palavra.** A primeira versão deixava ~10 frames de respiro no começo de quase todo clipe: o detector de silêncio conta respiração como som. Calibrado contra os cortes dele: início a ~10 ms da palavra.
- **Correções dele no F1/Huberman (v02):** respiro forte no começo do clipe (até ~0,5 s, sem tom) e respiro no meio da frase; o fim do clipe ele mantém. Conteúdo: terminou no punchline, tirou item de lista repetido, trocou um take pelo outro.
- **Não confiar em palavra estranha da transcrição:** o "câncer" que eu tirei era um "com" esticado; ele devolveu.
