# Aprendizado dos Reels (vale mais que o padrão)

Cada lição: regra, por quê e evidência. Grave aqui só o que o Juliano aprovar.

## 11/10/2026: Sidemen (Leva 01 - Teste skill Sidemen)
- **Música "aquém" do esperado** na primeira tentativa: ele deixou a música para depois e pediu foco em B-roll e tela dividida. Lição: não gastar a rodada inteira na música antes de o visual estar aprovado.
- **Frase de efeito depois do clímax fica quase sem música.** "Quem domina a atenção domina o dinheiro" ainda faz parte do clímax do "1 bilhão": riser + impact antes e quase silêncio na frase.
- **B-roll vem da internet**: ele não tinha nenhum material do Sidemen. Pode baixar imagens (curl) e tirar prints.
- **Legendas como lista de ajustes**: aprovado como método enquanto o Bridge não mexe em legenda.

## 18/10/2026: Shorts Outubro (Leva 02, 5 Reels), aprovado ("ficou muito bom")
- **70% de cobertura alternando foto, vídeo e print** funcionou: 108 clipes, 69–74% por Reel.
- **Um vídeo principal por pessoa** e vários trechos dele; segundo vídeo só quando ele cita outro.
- **Print do YouTube no momento da citação**, com dados reais. O "Goodbye" do Colin & Samir não existe mais: foi usado o "We quit YouTube." e avisado. Ele preferiu assim a um print inventado.
- **Tela dividida com fundo da cor da borda** para mídia pequena (ex.: gráfico "Creator Economy" em 1:45): legível e inteira dentro da metade de cima.
- **Sound design copiado da Sequence 01 de agosto e mesclado** entre os Reels (tabela em `padrao.md`).
- Técnico: colocar vídeo sobre imagens comeu 0,1 s de várias e apagou duas (47–52 s). Conferir clipe por clipe depois de cada lote. Os vídeos do Yes Theory vieram em 360p com áudio: baixar de novo em 1080p só com imagem e trocar a mídia.

## 01/11/2026: Sidemen, Red Bull e Cleo (Shorts outubro final)
- **Nunca subclipe, tudo editável, mesmo que demore.** Coloquei B-rolls como subclipes e ele não conseguia esticar os vídeos. Vídeo entra inteiro, só com in/out. Os 56 clipes foram trocados pelos arquivos originais.

## Vindas dos docs (18/10/2026, Mark Rober v03), valem aqui também
- **Nada de banco de imagem nem IA, nunca.** Só material real da pessoa: foto/vídeo dela, documento, matéria, print, lugar real, conteúdo do canal. "Não precisa exemplificar tanto." A meta de 70% nunca justifica foto genérica.

## 04/11/2026: decupagem pela skill (teste: Hacksmith, Red Bull, Cleo Abram, F1, Huberman)
- **Decupagem virou etapa opcional da skill** (`decupagem.md`). Ele às vezes ainda decupa na mão.
- **Respiro não entra, o corte é em cima da palavra.** A primeira versão deixava ~10 frames de respiro no começo de quase todo clipe: o detector de silêncio conta respiração como som. Calibrado contra os cortes dele: início a ~10 ms da palavra.
- **Correções dele no F1/Huberman (v02):** respiro forte no começo do clipe (até ~0,5 s, sem tom) e respiro no meio da frase; o fim do clipe ele mantém. Conteúdo: terminou no punchline ("quem domina a atenção domina o dinheiro", tirou "E a Fórmula 1 percebeu isso"), tirou item de lista repetido ("pegar sol e cuidar do ciclo circadiano"), trocou o take do "que pagam pra aparecer" pelo outro, tirou "Hoje esse canal" de um take repetido.
- **Não confiar em palavra estranha da transcrição:** o "câncer" que eu tirei era um "com" esticado; ele devolveu.
- Ficou "muito bom" (aprovado como base). Resultado do teste às cegas antes das correções: 96% (Red Bull) e 93% (Cleo) das palavras iguais às dele.

## 06/11/2026: realinhamento do teste F1/Huberman (regra aprovada)
- **B-roll nunca desalinhado da V1.** Bloco de B-roll (troca entre tela cheia e tela dividida) começa e termina num corte da V1; o reenquadramento do Felipe vale para o clipe inteiro, nunca keyframe no meio. Por quê: a troca no meio da fala "gera uma sensação muito estranha no corte". Dentro do bloco, as mídias podem trocar em qualquer ponto.
- Evidência: na v03, 12 de 16 blocos começavam ou terminavam no meio de um clipe e 23 clipes da V1 tinham keyframe de troca. Realinhado ao corte mais próximo (a foto do fan zone esticou até 57,5 s para cobrir o clipe inteiro; a da OMS encolheu para o clipe do "surgiu a pandemia").

## 18/11/2026: legenda em duas faixas (regra, dita no Felipe em 16/11 e repetida no GTA VI do CHZ)
- **Duas faixas de legenda: a 2 só com a tela dividida, a 3 só com a tela cheia.** Cada uma tem um estilo e ele mexe em lote. Gere dois SRTs (`..._tela_dividida.srt` e `..._tela_cheia.srt`) e importe na ordem: dividida e depois cheia.
- **Nenhuma legenda atravessa a troca.** Uma legenda de tela cheia não pode invadir a tela dividida, nem o contrário. Se cruzar o corte da V1, quebre a legenda pelas palavras: cada palavra vai pro lado do meio dela, e o início e o fim ficam presos no corte.
- **Sincronia pelo áudio, não pela legenda do Premiere.** A legenda gerada pelo Premiere atrasou na mediana 0,18 s, chegando a 0,5 s no fim do vídeo. Monte o áudio da A1 como está na timeline (o `audio.wav` de cada bruto, clipe a clipe, na posição dele) e transcreva com o `fala`. Cada legenda começa 0,06 s antes da primeira palavra e termina no início da seguinte (ou 0,25 s depois da última palavra, se a pausa passar de 0,6 s). Exemplo em `scripts/legendas_duas_faixas_exemplo_gta.py`.
- Gancho em PNG (caixa alta, Inter Bold, caixa da cor do cliente, na linha da divisão). Por isso as legendas do gancho saem do SRT.

## 11/12/2026 — Reels sempre em 1080 (regra)
- **Sequência de Reel é 1080×1920, nunca 4K**, mesmo com bruto 4K (`create_sequence_from_clips` pega 2160×3840 do bruto: troque com `setSettings` antes de montar, ou converta no fim).
- Conversão de sequência pronta: `Felipe/02. Vídeos/03. Shorts/12. Dezembro/para_1080.jsx` → `para1080('Reel_X_v01','Reel_X_v02_1080')`: clona, muda o frame, Scale do Motion ×0,5 e Blurriness ×0,5. Posição é normalizada e o Scale do Transform é relativo à camada: esses não mudam.
