---
name: decupagem
description: "Decupagem dos brutos de qualquer cliente da deNoise no Premiere (aqui, com o perfil dos Reels do Felipe) - tira os retakes, falsos começos e conversa de bastidor, deixa todo o conteúdo, corta em cima da palavra sem respiro e entrega direto numa sequência nova na timeline. O estilo de cada cliente fica num perfil. Use sempre que o pedido envolver decupar, decupagem, \"corta os retakes\", bruto sem decupar, vídeo novo que chegou só com os brutos, ou quando outra skill (reels-felipe, docs-felipe, th-felipe, videos-chz, producao-*, youtube-calibase, reels-calibase, timeline-bruno) precisar da fala decupada, mesmo que o usuário não cite esta skill. Também compara a decupagem do Claude com a versão que o Juliano ajustou, para aprender."
---

# Decupagem

Trate o Juliano de forma informal, em português, e nunca o chame de "senhor". Carregue junto a **premiere-base** (Bridge, ExtendScript, armadilhas).

A decupagem é a primeira etapa de todo vídeo que chega só com bruto. Ela é parecida em todo cliente; o estilo de edição vem depois, na skill do cliente. Por isso esta skill é chamada pelas outras.

| Arquivo | Conteúdo |
|---|---|
| `references/tecnica.md` | **Onde** corta: palavra, respiro, pausas, fps, áudio separado, montagem na timeline. Vale para todos |
| `references/perfis/` | **O que fica**, por cliente e formato. Leia o perfil antes de decidir os índices |
| `references/aprendizado.md` | **Leia primeiro.** Regras dele, correções e a lista de decupagens já feitas (pares para treinar) |
| `scripts/decupagem.py` | `transcrever`, `texto`, `cortar`, `tirar`, `conferir`, `jsx`, `comparar` |

Script: `python3 "$HOME/.claude/skills/decupagem/scripts/decupagem.py" <comando> ...`

## Regras do Juliano (21/11/2026)

- **A regra é sempre a mesma: tirar os retakes e deixar todo o conteúdo.** Ele assiste, ajusta, e a skill melhora a partir do ajuste dele. Só corte conteúdo quando o perfil do cliente mandar (hoje só o Felipe Reels).
- **Sem aprovação de texto antes.** Decida os índices sozinho e entregue direto na timeline. Ele prefere ver lá.
- **Sempre numa sequência nova** (`<nome>_decupagem_Claude`), nunca por cima de uma que ele já mexeu. Depois que ele mexe, a V1/A1 é dele.
- **Vídeo que chega só com bruto:** a decupagem é a primeira etapa, não precisa ele pedir. Se ele já decupou, não refaça.

## Perfis

| Perfil | Quando | Estado |
|---|---|---|
| `padrao.md` | Cliente ou formato sem perfil | regra geral |
| `felipe-reels.md` | Reels/Shorts do Felipe | aprovado (sai "100%") |

Formato novo: use o `padrao.md` e crie o perfil depois da primeira correção dele.

## Fluxo

Pasta de trabalho por bruto: `<leva>/99. Temp/decupagem/<nome>/`. Brutos sempre em `01. Brutos` da leva (se vieram do Drive, baixe antes; nunca importe do Drive sincronizado).

1. **Ler** `aprendizado.md` e o perfil.
2. **Transcrever** cada bruto: `decupagem.py transcrever BRUTO PASTA`. Grava o fps do bruto no `info.json`.
3. **Ler o texto** (`decupagem.py texto PASTA`) de **todos os brutos em ordem**, procurando retake dentro do bruto e **entre brutos** (fim de um refeito no começo do seguinte).
4. **Decidir os índices** que ficam pelo perfil e **cortar**: `decupagem.py cortar PASTA "7-30,50-127,..."`. Guarde os índices em `PASTA/manter.txt`.
5. **Conferir**: `decupagem.py conferir PASTA`. Procure frase repetida e palavra cortada; tire com `decupagem.py tirar PASTA "41.36-43.14,..."` e repita até ficar limpo.
6. **Montar** na sequência nova: `create_sequence_from_clips` com o bruto (pega fps e resolução dele); **vídeo vertical: sequência sempre 1080×1920, 30 fps, seja qual for o arquivo** (regra geral, 22/12/2026), com o bruto 4K em escala 50 e os cortes calculados em segundos se o bruto não for 30 fps, depois `decupagem.py jsx SEQ_ID saida.jsx PASTA1:"Item1" PASTA2:"Item2"` e `execute_extendscript`. Vão entre vídeos com `DECUP_VAO` (s). Detalhes em `tecnica.md`.
7. **Conferir na timeline**: dump de V1/A1, todo clipe no frame planejado, sem lasca de 1 frame. Opcional: `edicao-base/scripts/checar_cortes.py`.
8. **Entregar**: `o_que_tirei.md` na pasta de decupagem (por bruto: minutagem e texto do que saiu), duração final por vídeo, o que ele precisa ouvir (trechos em dúvida, "corta essa parte" que não foi regravado) e que você não ouviu o áudio. Não salve o projeto sem ele pedir.

## Aprender com o ajuste dele

Quando ele ajustar a decupagem (ou na rotina deAprendizado de sexta):
1. Dump da sequência dele (TSV `faixa, start, end, in, nome` em ticks; `premiere-base/scripts/dump_prproj.py` serve sem abrir o Premiere).
2. `decupagem.py comparar PASTA dump.tsv "Item"` para cada bruto: o que ele tirou, o que devolveu, onde (início, fim, meio).
3. Separe **técnico** (respiro, borda, pausa) de **conteúdo** (frase, take, final) e mostre com números.
4. Grave só o que ele aprovar: conteúdo no perfil, técnico em `tecnica.md`, e uma linha datada em `aprendizado.md`. Com 2–3 vídeos aprovados no mesmo formato, o perfil passa de "em treino" para "aprovado".
