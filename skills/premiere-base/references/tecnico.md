# Notas técnicas: Premiere via MCP Bridge e ExtendScript

Tudo aqui foi testado entre 10 e 19/10/2026 (Premiere 26.5). Acrescente o que descobrir de novo.

## Ritmo e segurança
- Timeline pesada (mais de 300 clipes): lotes de **~20 operações**, um por vez, conferindo a contagem. Paralelo derruba o Bridge.
- Antes de mexer, confirme `app.project.activeSequence` e use sempre o ID da sequência (o usuário troca de aba).
- **Ao trocar um clipe por uma versão nova, use a posição atual do clipe antigo** (procure pelo nome na hora), nunca uma minutagem guardada: ele redecupa entre rodadas e tudo desliza.

## Padrão de script
- Escreva o `.jsx` no scratchpad com `function main(){...}` e chame `$.evalFile(lib.jsx); $.evalFile(script.jsx); return main();`. O `evalFile` sozinho devolve `undefined`.
- Acentos dentro de `.jsx`: use escapes `á` (o evalFile não lê UTF-8).
- Erros: `try{...}catch(e){return 'ERR '+e+' line '+e.line}`.
- Arquivos escritos pelo ExtendScript saem com `\r`: `tr '\r' '\n'`.
- `eval` e `JSON` são barrados pelo Bridge: trate JSON como string (regex).

## Unidades
- Tempo: `Time.seconds`; ticks = 254016000000 por segundo (`importMGT` quer ticks **como string**).
- **Motion Position e Anchor são normalizados (0–1)**, inclusive no `set_clip_position` do Bridge, que **não** usa pixels.
- Fill: escala = `max(W_seq/w, H_seq/h)·100`. Para enquadrar no rosto mantendo o Fill: `pos = 0,5 + (anchor − 0,5)·dim·scale/frame`.
- Still: a escala é relativa ao quadro (num 1080 de largura, 100% = largura do quadro). Pra cobrir a metade de cima de um 9:16: escala = 88,9 × w/h.
- Stills começam em tempo de mídia 3600 s (o inPoint de um PNG não é 0).
- `split_clip` usa tempo relativo ao clipe: prefira `razor_timeline_at_time`.
- `add_to_timeline_batch` com sourceIn/Out em still deixa 1 frame a menos: corrija com `trim_clip`.
- Label: `set_color_label` no **item do projeto** antes de pôr na timeline (Rose = 6, Mango = 7, Magenta = 11).

## Leitura
- Transcrição: dentro do .prproj (gzip), em `<TranscriptData Encoding="base64">`, uma por mídia. Os in-points dos cortes ficam em AudioClipTrackItem → SubClip → AudioClip `<InPoint>`. Use `scripts/transcricao.py`.
- Texto de Graphics (Essential Graphics) não é legível por script: exporte frames.
- Clipes feitos com o **Remix** aparecem sem projectItem (null).
- Ler o XML do .prproj direto (gunzip) é útil pra projetos com mídia offline ou de outro computador.

## Escrita
- Colocar: `item.setInPoint(t,4); item.setOutPoint(t2,4); track.overwriteClip(item, start)` e depois `clearInPoint/clearOutPoint`. **Sempre** com in/out, senão o clipe apaga o resto da faixa. O overwrite encaixa no frame: procure o clipe colocado com tolerância de ~0,05 s.
- Mover: `clip.move(T(delta))`. `clip.start = T(x)` estica a cabeça sem mudar o inPoint (acerte com `clip.inPoint`). `clip.end = T(x)` apara o fim. Apagar: `clip.remove(false,false)`.
- **Não dá pra copiar um clipe da timeline** (Graphic, nest colado, etc.): o script só coloca **itens do projeto**. Para um conjunto pronto do usuário (ex.: transição em Graphics), deixe marcadores "Colar …" e ele cola com Cmd+V; ou peça que ele transforme o conjunto numa nested sequence, que vira item do projeto.
- **Nunca una `Graphic`** ao juntar picotes: todos têm o mesmo nome e textos diferentes.
- Faixas novas: QE `seq.addTracks(nVideo, idxV, nAudio, 1, idxA, 0, 0)`. Inserir faixas desloca os índices das de cima.
- Marcadores: `seq.markers.createMarker(t)`, depois `name`, `comments` e `end` (em segundos). `m.end = T(...)` derruba o script.
- Volume: `db()` da `lib.jsx`. Níveis por keyframe com `lvl()`.

## Efeitos (só via QE)
- `qe.project.getVideoEffectByName('Transform' | 'Gaussian Blur' | 'Gaussian Blur (Legacy)' | 'Lumetri Color' | 'Lens Distortion')` + `qeItem.addVideoEffect(fx)`. O QE só funciona na **sequência ativa**; o DOM funciona por nome.
- matchNames: Transform = `AE.ADBE Geometry`; Gaussian Blur = `AE.ADBE Gaussian Blur 2` (o "Gaussian Blur" novo aparece como `AE.Impact_Blur_FX`, com `Amount`); Lumetri = `AE.ADBE Lumetri`; Opacity = `AE.ADBE Opacity`; Motion = `AE.ADBE Motion`.
- Transform da Adjustment Layer: ligue `Uniform Scale` e anime `Scale Height`. Desligue "Use Composition's Shutter Angle" para usar `Shutter Angle` próprio.
- Lumetri por índice: 14 temp, 15 tint, 16 sat, 20 contraste, 21 highlights, 22 shadows, 23 whites, 24 blacks, 40 faded, 42 vibrance, 43 sat criativa, 110 vinheta, 113 feather.
- Crop: está no componente Motion em alguns projetos ("Crop Top/Bottom") ou como efeito Crop; leia com `prop()` antes de setar.

## Keyframes
- **Nunca lineares.** O ExtendScript não ajusta alças de bezier: grave a curva frame a frame (`scripts/ease.py` → `ease.json`, `setKeys`).
- `set_keyframe_interpolation` do Bridge **zera o valor do keyframe**: não use. `setInterpolationTypeAtKey(t,5)` (bezier) funciona no DOM, mas as alças ficam no padrão.
- `setTimeVarying(false)` apaga os keyframes antigos.

## Texto
- `add_text_overlay` com Basic Title.mogrt diz que funcionou, mas renderiza vazio.
- **Texto editável funciona** com um .mogrt **feito no After Effects**: `seq.importMGT(caminho, String(seg*254016000000), vIdx, aIdx)` + `clip.getMGTComponent()`. A propriedade de texto devolve JSON: troque `"textEditValue":"..."` e `"fontEditValue":["Inter-Black"]` por regex e `setValue(v,true)`.
- .mogrt feito no Premiere vira Graphic nativo, com `Source Text` binário: qualquer `setValue` deixa em branco.
- Alternativa sempre segura: PNG gerado em Swift/AppKit.

## Limitações (não tente, avise)
- **Adjustment Layer não se cria por script** (o `add_adjustment_layer` gera um PNG transparente inútil). Peça para criar pela UI; depois ache com `item.isAdjustmentLayer()`.
- Aplicar preset (.prfpset) ou Remix: leia o preset e reproduza os valores.
- Transições de áudio (Cmd+Shift+D) não são confiáveis por script.
- Legendas (caption track) o Bridge não lê nem move: gere uma lista de ajustes para ele aplicar.
- Cor de clipe já na timeline: só pela UI.
- Área de transferência (Cmd+C/Cmd+V) não funciona em segundo plano.

## SFX (picos medidos, em s desde o início do arquivo)
Impact 01 = 0,34 · 02 = 0,54 · 03 = 0,20 (**banido**, "parece um sino") · 04 = 0,66 · 05 = 0,94 · Woosh 01 = 0,40 · 02 = 0,42 · Riser Long 01 = 2,40 · 02 = 1,94 · 03 = 4,80 · 04 = 5,52 · 05 = 4,48 · Riser Super 01 = 1,84 · Riser Sword = 1,70 · Kodak shutter = 0,30 · Vocal Cadence = 5,4. Posicione com início = corte − pico.

## Ferramentas locais
- `afconvert`/`afinfo` (macOS) para áudio; Swift + AppKit/Vision/AVFoundation para imagem, rostos e vídeo.
- `~/.local/bin/yt-dlp`, `~/.local/bin/ffmpeg`, `~/.local/bin/ffprobe`, `~/.local/bin/gh` (todos fora do PATH).
- Fontes: Inter Bold/Italic/Medium/SemiBold em `~/filmcraft/assets/fonts/` (sem Inter Black: use Bold + stroke −4,5).
- Sem PIL, sem fontTools instalados. Não instale pacotes sem pedir.

## Aprendido em 20/10/2026 (cliente B, Micro VSL ganchos)
- `verify_premiere_connection` sempre devolve `readOnly: true` (está fixo no código do Bridge, em discovery.js). Não quer dizer que o projeto está travado.
- **PROIBIDO subclipe na timeline (regra do Juliano, 01/11/2026):** `createSubClip` trava a duração e ele não consegue esticar o clipe. Sempre coloque o arquivo inteiro com in/out. B-roll sem áudio: baixe só imagem (`bv*`) e coloque o item original; se o arquivo tiver áudio, remova o áudio do clipe na timeline depois.
- Ao colocar várias vezes o mesmo item: `setInPoint(0,4)`, `setOutPoint(fim,4)`, `setInPoint(inicio,4)`, nessa ordem. Com o in/out anterior ainda ativo, o overwrite pode não colocar nada e não dá erro: confira a contagem. `clearOutPoint` nem sempre limpa; não afeta esticar o clipe na timeline.
- `getMediaPath()` pode vir com `/Volumes/Macintosh HD` na frente e com acento decomposto (NFD). Para achar um item pelo caminho, compare sem esse prefixo e sem acentos.
- `importFiles` às vezes não importa nada e mesmo assim devolve true: confira a contagem do bin depois.
- PNG regerado com o mesmo nome só atualiza no Premiere depois de `item.refreshMedia()`.
- A Poppins da Adobe Fonts fica em `~/Library/Application Support/Adobe/CoreSync/plugins/livetype/.r/.37522.otf`. Registre com `CTFontManagerRegisterFontsForURL` para usar no Swift.

## Aprendido em 21/10/2026 (cliente C, matéria da Vans)
- **Não usar WKWebView (Swift) para print de site**: dispara pedido de senha do Keychain no Mac do Juliano. Para matéria, baixe o HTML com `curl` e monte o cartão com o texto literal; sites com Cloudflare (shop-eat-surf, fashionista) bloqueiam curl.
- Recorte de produto sem fundo: Vision `VNGenerateForegroundInstanceMaskRequest` + `generateMaskedImage(... croppedToInstancesExtent: true)` funciona bem em tênis.
- `NSBitmapImageRep` lido de PNG não aceita `setColor`: desenhe num rep novo RGBA e mexa em `bitmapData`.
- **Frame fantasma (21/10/2026):** 88 de 129 fotos tinham início/fim fora da grade de frames (tempos em segundos tipo 168,001) e havia 45 vãos de fração de frame entre fotos coladas. Correção na `lib.jsx`: `snapTicks(seg)` arredonda para `Math.round(seg*254016000000/timebase)*timebase`, `TT(ticks)` cria o Time por ticks e `place()` usa os dois. Para conferir: `Number(clip.start.ticks) % Number(seq.timebase) == 0` em todos e `(start − end anterior)/timebase` nunca entre 0 e 3.

## Aprendido em 30/10/2026 (cliente C, 10 itens)
- Still com `place()` sem inPt coloca a duração inteira: use `item.setInPoint(0,4); item.setOutPoint(dur,4)` (JPG importado vem com in=0, out=5) e depois `c.end=TT(en)`. Com folga zero o clipe não come o vizinho.
- `refreshMedia()` em lote (39 itens de 4K, com a sequência aberta) deixou o Bridge sem resposta e o Premiere a 100% de CPU. Faça em lotes pequenos, um por vez.
- Sem mexer no ExtendScript dá pra ler os cortes: `AudioClipTrackItem` (Start/End) → `SubClip` → `AudioClip` `<InPoint>` no XML do .prproj.

## Aprendido em 22/10/2026 (deLegenda no deCupagem)
- Legenda nativa a partir de SRT: `importFiles([srt], true, bin, false)` e `seq.createCaptionTrack(item, 0, Sequence.CAPTION_FORMAT_SUBTITLE)` funcionam no 26.5. O DOM não expõe as faixas de legenda (`seq.captionTracks` não existe): confira pelo `exportFramePNG`, que mostra a legenda. SRT com BOM UTF-8 mantém os acentos.
- `execute_extendscript` recusa script inline com `eval(...)` ("Script validation failed"): grave um `.jsx` com `function main()` e chame `$.evalFile(lib); $.evalFile(teste); return main();`.
- **`place()` come 0,2 s do vizinho (27/10/2026):** o out-point vai com +0,2 s de folga e o `overwriteClip` apaga esse pedaço do clipe que já estava logo depois; o `place` corta o fim do novo, mas o início do vizinho fica comido (vão de ~4 frames). Ao colocar um clipe colado **antes** de outro já existente, depois devolva o início do vizinho: `viz.start = TT(novo.end.ticks)` e confira que o `end` dele não mudou.
- **Vários projetos abertos:** `app.openDocument()` abre outro .prproj e o torna `app.project`; `app.projects[i].sequences` de um projeto que não é o ativo vem vazio. O `path` volta com acento decomposto (NFD): compare pelo `name`. Feche com `closeDocument(0,0)` (sem salvar). O texto de Graphics não sai pelo `getValue()` (vem binário): leia o `InstanceName` do componente Text no XML do .prproj.

## Aprendido em 01/11/2026 (Reels Felipe, Sidemen/Red Bull/Cleo)
- Folha de contato com `-skip_frame nokey` mostra o keyframe anterior, não o tempo do rótulo (erro de vários segundos). Para escolher in-point, confira o frame exato com `-ss t`.
- Neste projeto o still entra em pixels reais (escala 100 = tamanho do arquivo), não ajustado ao quadro. Cobrir a metade de cima: `max(1080/w, 960/h)·100`; inteira: `min(0,92·1080/w, 860/h)·100`. Teste um clipe antes do lote.
- Tela dividida com zoom em Adjustment Layer acima do Felipe: desligue o clipe do zoom (`clip.disabled=true`) nos cortes com B-roll; senão ele desloca o Felipe.
- `tile` do ffmpeg zera ao mudar o formato do pixel entre imagens: use `format=rgb24` + `xstack`.

## Aprendido em 01/11/2026 (cliente D, B-rolls da Leva 01)
- `download_file_content` do Drive: acima de ~500 KB a resposta vai para um arquivo em `tool-results/` (JSON com `content` em base64 e `title`). Decodifique com Python. Limite de 10 MB por arquivo; link público `uc?export=download` não serve para pasta privada.
- Mover projeto aberto: `app.project.saveAs(caminho)` troca o projeto de lugar sem quebrar nada; depois mova o `.prproj` antigo para `99. Temp`.
- `tile` do ffmpeg também zera quando o tamanho do frame muda (vídeo 4:3 no meio): normalize cada JPG antes de montar a folha.

## Aprendido em 02/11/2026 (cliente D, legendas da Leva 01)
- Script não edita nem apaga faixa de legenda. `createCaptionTrack` sempre cria faixa nova ao lado das antigas, então confira o SRT inteiro **antes** de importar. O `exportFramePNG` mostrou só a faixa mais nova, e ele grava com `.png` duplicado se o caminho já terminar em `.png`.

## Aprendido em 02/11/2026 (cliente D, ajustes de split e cortes)
- `duplicate_sequence` deixa a **cópia** como sequência ativa: volte com `app.project.openSequence(id)` e edite sempre pelo ID.
- Mover a cabeça de um clipe: `clip.start = ...` e depois `clip.inPoint = in + delta`. Sem checar, o in de `07 color.mp4` foi para −0,033 s: corrija para 0.
- As legendas do .prproj ficam em `CaptionDataClipTrack` → `CaptionDataClipTrackItem` (`Start`/`End` na timeline) → `SubClip` → `TranscriptClip` (`InPoint`/`OutPoint`); o texto e o estilo ficam no `Block`. Dá para ler as legendas atuais daí; o SRT antigo fica defasado depois da decupagem.
- **Mover legenda sem perder estilo (testado):** numa cópia do `.prproj` (gunzip, patch, gzip), some o mesmo delta em `End`+`OutPoint` da legenda e `Start`+`InPoint` da seguinte. Ache a faixa pela sequência (`Sequence` → `TrackGroup` → `Track ObjectURef`). A cópia abriu no Premiere com estilo e texto intactos. Para conferir: `exportFramePNG`.

## Aprendido em 30/10/2026 (cliente C, .mogrt do After Effects)
- `.mogrt` feito no AE funciona por script: `seq.importMGT(caminho, String(ticks), vIdx, aIdx)` (~0,15 s) e `clip.getMGTComponent().properties`. Texto: troque `"textEditValue"` por regex e `setValue(v,true)`, com `\r` para quebrar linha. Checkbox e slider aceitam `setValue` direto.
- **Cor parcial num campo só:** expressão no Source Text que tira os `[colchetes]` e faz `thisProperty.style.setText(limpo).setFillColor(cor, inicio, n)`.
- Rodar script no AE: `osascript` + `DoScriptFile`. AE em português: use `effect("X")(1)`, não `("Slider")`/`("Checkbox")`. Sem "Permitir scripts gravar arquivos" o script trava; exporte pelo botão do painel Gráficos essenciais (pede salvar o .aep antes). Slider publicado fica limitado a 0–100.
- Cliques em segundo plano não funcionam no AE: precisa de controle de tela.
- `importMGT` entra com a duração inteira do template e apaga o que vem depois na faixa: limpe a faixa e coloque do início para o fim. Máscara e modo de mesclagem dentro do `.mogrt` são ignorados no Premiere: desenhe o buraco na própria forma. `exportFramePNG` logo depois do import pode sair incompleto.
- Texto em `.mogrt` centralizado por `sourceRectAtTime` muda de altura conforme acento e descendente. Fixe a linha de base: `y = centro - (linhas-1)*entrelinha/2 + 0,364*tamanho`. Slider publicado vai de 0 a 100: multiplique na expressão para dar folga acima do padrão.

## Aprendido em 04/11/2026 (Felipe TH, marca-texto)
- **Modo de mesclagem por script:** Opacity → `properties[1]` ("Blend Mode", o primeiro dos dois). Normal = 18, **Multiply = 17**, **Screen = 22** (25/11/2026, conferido no XML), Texturize = 19, Darken = 3, Difference = 5, Hardlight = 8, Lighten = 11, Add = 14. O segundo "Blend Mode" (`properties[2]`) não muda nada. Para descobrir outro código: `seq.exportAsFinalCutProXML(caminho,1)` e procurar `<compositemode>`.
- `exportFramePNG` reflete o modo de mesclagem na hora. Muitos `exportAsFinalCutProXML` seguidos derrubam o Bridge: um por chamada.
- Revelar da esquerda pra direita ("passar o marca-texto"): keyframes em Motion → `Crop Right` (em %), com a curva do ease.
- Keyframe hold: `prop.setInterpolationTypeAtKey(t, 4, true)` depois de criar as chaves (4 = Hold; testado em 04/11/2026 com `getValueAtTime` no meio do intervalo). Útil pra trocar posição no meio de um clipe sem deslizar.
- Stills e vídeos entram em tamanho nativo (Scale 100 = pixels da mídia) quando o projeto não usa "Scale to frame size": escala de preenchimento = max(W/w, H/h)·100.

## Aprendido em 06/11/2026 (Reels Felipe, teste F1/Huberman)
- **Overwrite por cima de vídeo deixa sobra de 1 frame** do clipe de baixo (ex.: 97,567–97,600) quando o `put()` estica o `end` do novo. Depois de cada lote, procure clipes com menos de 0,05 s na faixa e remova.
- **Tela dividida ou cheia não se lê pelo valor exato da Position:** o Juliano reenquadra clipe a clipe (Y 0,62–0,79 dividida; 0,38–0,46 cheia). Use um limiar (Y > 0,6 = dividida), nunca o valor do padrão.
- Ele edita a V1 enquanto você trabalha (ripple de 2 frames muda tudo depois do ponto). Refaça o dump **antes** de calcular tempos de legenda/B-roll e compare a contagem com o anterior.
- Legenda em PNG: um PNG 2160×3840 por legenda, transparente, na escala 100 e Position (0,5; 0,5). 416 clipes em lotes de 60 (o último lote estourou os 45 s, mas terminou).

- **`place()` com folga comia o clipe seguinte (06/11/2026):** o out-point com +0,2 s fazia o `overwriteClip` cortar 4 frames do início do vizinho, e reduzir `c.end` depois não devolve. O `place()` agora usa a duração exata. Depois de colocar, procure vãos de 1–5 frames na faixa.
- **Marcadores:** `seq.markers` (getFirstMarker/getNextMarker) dá início, fim, nome e `comments`. O Juliano escreve os pedidos no comentário do marcador da sequência.

## Aprendido em 06/11/2026 (cliente B, aulas de Novembro)
- **`transcricao.py` erra com nomes de arquivo repetidos** (várias falas "Video falado.MOV" ou "Parte 1.MOV" de pastas diferentes): casa tudo com o mesmo bloco. Cada `<TranscriptData>` fica num `ExternallyProvidedTranscriptDocument` logo depois do `AudioMediaSource` da mídia; pegue o `<Media ObjectURef>` desse AudioMediaSource e leia o caminho em `<Media ObjectUID=...>` → `ActualMediaFilePath`. Assim cada transcrição vai pra pasta/arquivo certo.
- **`qe ... exportFramePNG(T(s).ticks, ...)` devolveu o mesmo frame para todos os tempos** (playhead), sem erro. Para conferir pontos da timeline use a ferramenta `export_frame` do Bridge (sequenceId, time em segundos, outputPath), uma chamada por frame.
- `createNewSequenceFromClips(nome,[item],bin)` cria a sequência com as configurações do clipe; depois remova o clipe e monte do zero.
- B-roll de vídeo colocado com `overwriteClip` na V2 leva o áudio pra A2: remova os clipes da A2 depois (B-roll entra só com imagem).

## Aprendido em 08/11/2026 (cliente E, 8 vídeos de novembro)
- Sequência vertical a partir de clipe de iPhone: `createNewSequenceFromClips` dá 1080×1920 mas com timebase de 29,996 fps. Corrija: `st=s.getSettings(); t.ticks="8467200000"; st.videoFrameRate=t; s.setSettings(st)` (30 fps exatos).
- Escala no quadro 1080×1920: MOV 1080p girado = 100, MP4 720p do SharePoint = 150, 4K = 50. JPG de iPhone já entra preenchendo.
- .mogrt feito pelo MCP do After Effects (`egp.add_property` + `egp.export_mogrt`, sem eval) funciona no `importMGT`; o texto troca pelo regex do `textEditValue` e mantém a fonte. Caixa que acompanha o texto: expressão `sourceRectAtTime` no Size/Position do retângulo. Ao criar texto pelo MCP do AE, desligue `allCaps` e `applyStroke` (vieram ligados).
- `app.quit()` pelo ExtendScript fecha o Premiere (salve antes).
- **Correção do Juliano (08/11/2026):** `createNewSequenceFromClips` com clipe de iPhone cria a sequência em **Rec. 2100 HLG**. Errado. Crie sempre pelo preset `Social Media Portrait 9x16 30 fps` (BT.709, 30 fps, 1080×1920): `app.enableQE(); qe.project.newSequence(nome, "/Applications/Adobe Premiere Pro 2026/Adobe Premiere Pro 2026.app/Contents/Settings/SequencePresets/Social/Social Media Portrait 9x16 30 fps.sqpreset")`. Confira com `s.getSettings().workingColorSpace.name` == "Rec. 709". Os clipes HLG ficam com tom correto nela.

## .mogrt: variações de cor e testes (aprendido em 08/11/2026, cartelas cliente A)

- **Mudar a cor por script no After não muda o padrão do controle do Essential Graphics.** O AE guarda o valor de cada controle separado (`CVal`/`CDef` no .aep) e o Premiere lê o padrão de `definition.json › sourceInfoLocalized › capsuleparams › capParams[].capPropDefault`. Exportar V1/V2/V3 da mesma comp só trocando cores sai tudo com a cor da V1. Comp duplicada (`comp.duplicate`) zera os padrões (preto e slider 0).
- Solução usada: exportar e depois gravar as cores nos 3 lugares (`clientControls[].value`, `capPropDefault` e `CVal`/`CDef` do .aep dentro do `project.aegraphic`, floats big-endian RGBA) + `capsuleID` novo. Script de exemplo na sessão de 08/11 (`patch_mogrt.py`).
- Para testar no Premiere, **importe com capsuleID novo**; o mesmo ID reaproveita o item antigo do projeto.
- Texto de mogrt pelo Bridge: `set_effect_property` (componente "Graphic Parameters") com o **JSON completo** (fonte, tamanho, `fontTextRunLength`) e só trocar `textEditValue`; mandar só `{"textEditValue":...}` faz o texto sumir.
- **`remove_from_timeline` é ripple por padrão**: fecha os vãos de todas as faixas (inclusive V1/A1). Sempre passe `deleteMode: "lift"`.

## Aprendido em 08/11/2026 (entrevista cliente D)
- **Não confie no índice da faixa entre um script e outro.** O Juliano duplicou a V1 na V2 e subiu a moldura pra V3 no meio do trabalho; o script seguinte mexeu em `videoTracks[1].clips[0]` achando que era a moldura e esticou o clipe dele. Procure o clipe **pelo nome** (`clip.name`) e liste as faixas antes de cada lote.
- `createNewSequenceFromClips` + `place()` deixou 1 frame de vão na A1 entre dois cortes (o áudio terminou em 452,2333 e o próximo começa em 452,25, a 60 fps). Depois de colocar, confira o fim de cada clipe de áudio contra o início do seguinte.
- **Regerar um .mov (ProRes) com o mesmo nome enquanto o Premiere usa o arquivo deixa o clipe branco**, mesmo sem ficar offline e mesmo com `changeMediaPath` pro mesmo caminho. PNG relinka normal; vídeo não. Para vídeo, gere com `_v02` e faça `item.changeMediaPath(novo,true)`: mantém posição, duração e efeitos do clipe. O arquivo antigo vai pra `99. Temp`.

## Aprendido em 09/11/2026 (cliente A, cartelas Divorce Stories da um vídeo)
- **Abrir projeto com mídia em HD externo sem travar no Link Media:** gunzip do .prproj, troque `<ActualMediaFilePath>`/`<FilePath>` pelos caminhos locais (casando pelo nome do arquivo), gzip e abra com `app.openDocument(caminho,true,true,true,true)` (o 3º `true` pula o diálogo de localizar). O que não existe fica offline sem diálogo.
- **Dois projetos abertos:** `app.project` continua sendo o primeiro, e as ferramentas do Bridge (`export_frame`, `list_sequences`) só enxergam ele. Nos scripts, pegue o projeto por nome em `app.projects` (função `PRJ()`); fechar o outro com `closeDocument` foi bloqueado pelo classificador.
- **`seq.clone()` não põe a cópia no fim de `sequences`:** a lista é ordenada por ID. Pegue a cópia comparando os IDs antes/depois; nunca renomeie `sequences[numSequences-1]` (renomeei a sequência errada assim).
- **Cor de .mogrt por script:** `getValue()` devolve um inteiro empacotado e copiar esse número com `setValue` troca os canais (saiu ciano). Use `prop.setColorValue(255, r, g, b, true)`.
- **Conferir mogrt/faixas de cima:** o `exportFramePNG` do QE só devolveu a V1 no cursor. Funciona: `seq.setInPoint/OutPoint` + `seq.exportAsMediaDirect(mp4, ".../systempresets/4E49434B_48323634/01 - Match Source - Medium bitrate.epr", 1)` e frames com ffmpeg.
- Drive local (`~/Library/CloudStorage/.../Drives compartilhados`) deu "Operation timed out" em tudo. Acima de 10 MB o conector também recusa; arquivo de Drive compartilhado por link baixou com `curl -L "https://drive.usercontent.google.com/download?id=ID&export=download&confirm=t"`.

## Aprendido em 11/11/2026 (cliente B, .mogrt de texto feito por script no After 2026)
- Rodar script no AE: `osascript -e 'with timeout of N seconds' -e 'tell application "Adobe After Effects 2026" to DoScriptFile "x.jsx"' -e 'end timeout'`. Retorno `1` imediato = o AE está com janela modal aberta e recusou o script; peça para o Juliano fechar. Grave log em arquivo a cada passo (o script às vezes morre sem cair no catch).
- Antes de `addToMotionGraphicsTemplateAs`: `comp.openInViewer(); comp.openInEssentialGraphics();` e confira `canAddToMotionGraphicsTemplate(comp)`. Se for false e você adicionar mesmo assim, o AE abre um aviso modal e trava.
- `exportAsMotionGraphicsTemplate` com projeto nunca salvo abre a janela de salvar (modal): salve o .aep antes (`app.project.save(File)`). O segundo argumento é tratado como **pasta**: passe a pasta de destino, senão ele cria uma subpasta com o nome do .mogrt. Export pode levar 2–4 min (miniatura); espere em vez de rodar outro script.
- Caixa alta: `td.allCaps=false` derruba o script; use `td.fontCapsOption = FontCapsOption.FONT_NORMAL_CAPS`.
- No Premiere, o JSON do Source Text do .mogrt aceita trocar `textEditValue` (atualize `fontTextRunLength` para o novo comprimento); `fontSizeEditValue` e `fontFSAllCapsValue` são ignorados. Tamanho = escala do Motion; para não tirar a Posição do quadro, mantenha a Posição do .mogrt no ponto desejado e ponha `Motion Position = 0,5 + (P − 0,5)·(1 − k)`.
- O clipe do .mogrt não passa da duração do comp do AE (texto some depois de 10 s num comp de 10 s): faça o comp longo (120 s). Como o `importMGT` entra com a duração inteira e apaga o que vem depois na faixa, coloque em **ordem cronológica** e apare cada um logo depois.
- **Nunca `importMGT` numa faixa que tem clipes depois do ponto:** ele entra com a duração inteira do modelo (120 s) e apaga tudo no caminho, mesmo que você apare logo depois (11/11/2026: sumiram dois textos 25 s adiante). Use uma faixa vazia daquele ponto em diante ou coloque em ordem cronológica; confira com `seguro()` antes.
- Ao acrescentar um controle novo nos Gráficos essenciais do AE, a ordem das propriedades do .mogrt no Premiere muda: sempre procure por `displayName`, nunca por índice.
- Textos com acento escritos por script às vezes saíram em mojibake ("Voc√™"): gere o .jsx com `json.dumps(..., ensure_ascii=True)` e confira o `textEditValue` depois.
- **Salvar com dois projetos abertos (11/11/2026):** `app.projects[i].save()` devolveu ok e não gravou nada (o arquivo ficou com 2 KB). Funcionou `saveAs(mesmo caminho)` com o projeto ativo; confira o tamanho e a hora do `.prproj` depois de salvar.

## Aprendido em 13/11/2026 (cliente C, Itens que me arrependi e New Balance)
- **Input LUT da Lumetri por script:** `properties[6]` aceita só o índice dos 8 LUTs técnicos que vêm no Premiere (1–11). LUT personalizado (.cube) não entra: gravar o caminho em `LUTAsset` (`properties[128]`) não muda a imagem, e a pasta `~/Library/Application Support/Adobe/Common/LUTs/Input` não entra na lista. Deixe para o Juliano pela UI (Input LUT › Browse).
- **Premiere trava em lote grande de fotos 4K + `importMGT`:** duas vezes o ExtendScript passou de 45 s e o Premiere parou de responder (logs UXP parados, CPU ~33%). Só voltou matando o processo. Use lotes de no máximo 3 fotos e `app.project.save()` entre eles.
- **Nunca mande duas chamadas `execute_extendscript` na mesma mensagem:** elas rodam juntas e derrubam o Bridge.
- Bruto da Sony ZV-E10: 23,976 fps, S-Log3/S-Gamut3.Cine. O Premiere interpreta como Rec.709 (sem detectar o log).

## Aprendido em 13/11/2026 (tarde): inserir no meio da timeline
- `trackItem.move(offset)` move o clipe mas **não leva as transições** (crossfades de áudio da A1 ficam no tempo antigo, caindo no meio dos clipes, e os cortes novos ficam sem). Depois de empurrar clipes, refaça as transições pelo QE: `qeTrack.getTransitionAt(i).remove()` nas que não estão em corte e `qeItem.addTransition(qe.project.getAudioTransitionByName('Constant Power'), true, '00:00:00:04', '00:00:00:00', 0.5, false, true)` nos cortes sem. Lotes de ~100 (cada add varre os itens; 200 passa de 45 s). Sem sobra de mídia o Premiere põe a transição terminando no corte (2 frames): é normal.
- `marker.start = Time` dá "Illegal Parameter type 16"; use número em segundos (`m.start = seg`).
- Antes de qualquer script que dependa de tempo, releia a timeline: o Juliano edita entre uma chamada e outra (em 13/11 ele tirou 3,6 s e o primeiro script abriu o vão no lugar errado).

## 14/11/2026 (leva 4 Reels)
- `$.evalFile` de .jsx num caminho com acento ("Vídeos") passou a dar `IOError: File or folder does not exist` no meio da sessão, com `File.exists` = true. Guarde os .jsx gerados no scratchpad (caminho ASCII) e rode de lá. `eval()` dentro do execute_extendscript é barrado pelo Bridge ("Script validation failed").
- Premiere 27: o **Motion já tem Crop Left/Top/Right/Bottom** (propriedades do próprio Motion, em %). Use isso em vez de adicionar o efeito Crop pelo QE (o `addVideoEffect` do Crop não pegou).
- Vídeo de YouTube com tarja preta embutida: `ffmpeg -vf cropdetect` dá a área útil; escala pela área útil e Crop Top/Bottom no Motion.

## Aprendido em 15/11/2026 (cliente A, cartelas novas e sequência vertical de cortes)
- **`razor_timeline_at_time` erra em sequência clonada de 24 fps e passada para 30 fps** (`setSettings`): ele corta em `tempo × 0,8`, mesmo informando o timecode certo. Compense passando `tempo × 1,25` e confira as bordas com uma listagem dos clipes. As bordas ficam presas na grade da mídia aninhada (até ~0,13 s de diferença): ative os trechos com tolerância de 0,2 s.
- `open_project` num .prproj de outra versão cria uma cópia `Nome_1.prproj` (o original fica intacto) e devolve "did not activate", mas o projeto abre. Confira com `app.projects`.
- Projeto antigo com mídia em `Documents/deNoise/...`: troque os caminhos no XML (gunzip/gzip) para os brutos da leva antes de abrir, e não aparece o Link Media.
- Cor de `.mogrt` lida por `getValue()`: canais = bytes altos de cada 16 bits (A,R,G,B). Para copiar a cor do fundo para o logo, use `setColorValue(255,r,g,b,true)`.
- Com vários projetos abertos, `app.projects[i].save()` só grava de fato o projeto **ativo** (o outro volta sem erro e o arquivo não muda). Ative o projeto (`openSequence` de uma sequência dele) antes de `app.project.save()` e confira a data do arquivo.
- **Mogrts variantes (V1/V2/V3) do mesmo template:** depois de importar, o Premiere pode aplicar a cor de outra variante (provavelmente pelo ID interno igual). Fixe as cores por `setColorValue` com os valores do `definition.json` (`clientControls[].value`, floats 0–1) e confira em frame.
- `importMGT` reaproveita o item em `Motion Graphics Template Media` quando o nome é igual; se o .mogrt foi atualizado, confira o layout num frame antes de seguir.

## Rotação no arquivo (16/11/2026, Reels cliente B)
- Bruto de celular pode vir 3840×2160 com `rotation=-90` (é vertical). Antes de calcular escala, leia `ffprobe -show_entries stream=width,height:stream_side_data=rotation`. Vertical 2160×3840 numa sequência 1080×1920 = **50%**. Eu pus 88,9% achando que era horizontal e o Juliano corrigiu.
- `exportFramePNG` precisa de caminho num diretório que existe; o `$.evalFile` não pode apontar pra arquivo inexistente (falha silenciosa no lote).

## Aprendido em 20/11/2026 (cliente B, decupagem com áudio separado e PiP)
- **Áudio gravado à parte:** sincronize transcrevendo os dois áudios (Apple) e casando 4-gramas únicos; depois refine por correlação de envelope (python puro, ±0,3 s). Deu deriva zero em 28 min. Monte a V1 com a câmera (offset) e a A1 com o arquivo de áudio.
- `audioTrack.overwriteClip(item)` com um item que **tem vídeo** também joga o vídeo na faixa de vídeo de mesmo índice. Travar a V1 (`setLocked(1)`) só desvia o vídeo para a V2: apague depois os clipes de vídeo do arquivo de áudio.
- Item de 30 fps na sequência 23,976: o out-point arredonda para baixo e perde 1 frame; dê +1 frame de folga e deixe o clipe seguinte cobrir.
- `setInPoint(t, 1)` (só vídeo) em item com áudio deslocou o clipe para `t + in` na timeline. Use sempre `4`.
- Clipe de câmera numa faixa de vídeo alta (V9) criou uma **A4/A5 nova** com o áudio da câmera esticado até o fim (sequência foi para 42 min). Travar as faixas de áudio não impede: remova os clipes de áudio da câmera fora da A1 depois de cada colocação.
- **PiP com canto arredondado:** Track Matte Key é calculado no espaço da imagem ORIGINAL (antes do Motion e do Transform). Use uma máscara do quadro inteiro arredondada com raio = raio_final / escala (48/0,27 = 177 px) numa faixa acima (ela some sozinha), escala/posição no Motion ou Transform, e a borda PNG na posição final numa faixa de cima. O QE `addVideoEffect` põe o efeito novo **no topo** da pilha.
- `.mogrt` cliente B Texto Lado tem caixa de texto fixa: o texto medido no corpo 170 (Poppins Bold) não pode passar de ~3.200 px, em qualquer escala; o excedente é cortado sem quebra. `importMGT` entra com a duração do template e apaga o que estiver depois na faixa, mesmo ao corrigir um texto isolado.

## Aprendido em 21/11/2026 (cliente A, mutar palavra na sequência de cortes)
- `razor_timeline_at_time` com `videoTrackIndices: []` **corta todas as faixas de vídeo** (lista vazia = padrão). Para cortar só uma faixa, use o QE: `openSequence(id); app.enableQE(); qe.project.getActiveSequence().getAudioTrackAt(0).razor('HH:MM:SS:FF')`.
- Na sequência de cortes (24→30 fps) o razor cortou no tempo informado, **sem** o erro de ×0,8: confira sempre listando os clipes antes de compensar.
- `undo` do Bridge desfaz **uma faixa por vez** do razor, e um undo a mais desfaz a ação anterior do Juliano. Não use undo para consertar razor: deixe o corte (é invisível se os dois lados são contínuos) e avise.
- Mutar palavra ("bipar" da cliente A = mutar): whisper `-ml 1` no trecho do bruto + envelope RMS de 30 ms para achar as bordas; corta a A1 ~0,1 s antes e depois e desativa o pedaço. V1 fica inteira.

## Lotes grandes de .mogrt derrubam o Bridge (21/11/2026)
- Refazer ~170 máscaras (`importMGT` + encurtar) num script só passou dos 45 s, seguiu rodando e depois o Bridge parou de responder de vez (Premiere ocioso, painel sem resposta). Respeite o limite de **~20 `.mogrt` por chamada**, também para máscara: divida por minutagem (0–300 s, 300–600 s…).
- Exportar 160 frames com `exportFramePNG` numa chamada também passa dos 45 s, mas termina: espere e conte os arquivos.
- `clip.start` e `clip.end` de um `.mogrt` esticam sem limite; um `.mogrt` novo apaga os 5 s seguintes da faixa. Para pôr texto sem risco, use uma faixa vazia (V8) e coloque em ordem de tempo.
- Mesmo com 15 máscaras por chamada, o Premiere travou (CPU 40–100% por 20+ min, Bridge mudo) numa sequência com ~200 clipes na V3 logo depois de muitas fotos trocadas no disco. Depois de trocar dezenas de arquivos de mídia por baixo do projeto, **feche e reabra o projeto antes de mexer** (ele relê tudo de uma vez) e mantenha lotes de ~5–10 `.mogrt`. Sempre confira o auto-save mais recente antes de pedir para forçar o fechamento.
- **Track Matte aponta para o NÚMERO da faixa** (22/11/2026): se o Juliano apagar faixas vazias de baixo, tudo desce e o Matte continua no número antigo (o PiP parou de recortar). Depois que ele mexer, confira `properties[0]` do Track Matte Key = faixa atual da máscara. Borda branca de PiP some em fundo claro (slides creme).
- **Cor de efeito por script:** `setValue([r,g,b,a])` grava preto. Use `prop.setColorValue(a,r,g,b,true)` (0–255). Brilho branco em texto `.mogrt`: Drop Shadow branco, distância 0, suavidade ~150, opacidade 200; o Alpha Glow quase não aparece.
- **`exportFramePNG` logo depois de colocar mídia** pode sair com a camada ainda vazia (mostrou a V1 no lugar do B-roll): exporte de novo antes de concluir que falta mídia.
- **Refazer a decupagem com tudo já montado:** não mexa na sequência; gere uma `_v0N` nova e remapeie cada tempo velho → fonte → tempo novo pela lista de cortes (início que cai num vão tirado vai para o próximo início; fim vai para o fim anterior). Reaproveita textos, gráficos e mídia sem refazer plano.

## Cor: iPhone HLG e render do Remotion (23/11/2026, cliente E NOV09)
- Sequência criada de MOV do iPhone (HEVC **Rec. 2100 HLG**) nasce com `workingColorSpace` HLG: gráfico SDR fica com cor errada (salmão #FB7C66 virou #FFBA7C). Os vídeos entregues são Rec. 709. Corrija logo depois de criar: `st=s.getSettings(); st.workingColorSpace=st.workingColorSpaceList[0]; s.setSettings(st)` (Rec. 709; `autoToneMapEnabled` fica true e o iPhone é convertido certo).
- `createNewSequenceFromClips` com iPhone pode dar timebase quebrado (30,004 fps). Force `videoFrameRate.ticks='8467200000'` (30 fps) antes de colocar a decupagem.
- Render ProRes do Remotion **sempre com `--color-space=bt709`**: sem isso o arquivo sai com matriz 601 e tag "unknown", e o Premiere muda a cor.
- Conferir cor: medir pixel do frame exportado (`exportFramePNG`) contra o hex do manual com ffmpeg `crop=4:4:x:y,scale=1:1` + `-pix_fmt rgb24`.

## Aprendido em 23/11/2026 (cliente C, vídeo de perfume, tela dividida)
- No Premiere 27 o `getVideoEffectByName('Crop')` devolve objeto, mas o `addVideoEffect` falha (false). Use **`'Crop (Legacy)'`** (matchName `AE.ADBE AECrop`, propriedades Left/Top/Right/Bottom em %).
- Tela dividida vertical: mídia que cobre a metade de cima e é mais alta que 1920 px na escala usada (16:9 a 200%+, foto/vídeo vertical a 200%) passa da linha e cobre o apresentador. Corte a sobra com Crop Bottom = (altura_escalada/2 − 960) / altura_escalada × 100.
- **Copiar camada de ajuste com Lumetri entre sequências (23/11/2026):** coloque o mesmo item `Adjustment Layer`, adicione `Lumetri Color` via QE (uma vez por instância) e copie `properties[p].getValue()` → `setValue(v,true)` índice por índice. Bate tudo menos 18 seletores/conta-gotas (White Balance, Hue vs X Selector, Set/Add/Remove color), que não mudam o grade. O `copy_effects_between_clips` do Bridge **roda sem argumentos** num par padrão: nunca chame sem conferir o schema.
- **Adjustment Layer 3840×2160 numa sequência vertical** só cobre a faixa do meio a 100% (sobra faixa sem grade). Escale para 178%. A referência `GTA VI - v03 B-roll` do cliente C tem esse problema.

## Lições de 23/11/2026 (Hajime no Ippo v03)
- **In-point além do fim da mídia apaga a faixa**: `place()` com in maior que a duração do arquivo faz o clipe entrar longo e o overwrite engoliu 200 s da V2. Confira `in + dur ≤ duração` (ffprobe) antes de colocar. Folha de contato com `%{pts\:hms}` mostra `000107568` = 0:01:07.568, não 107 s.
- **`seq.clone()`** deixa a cópia ativa e ela não é a última da lista: ache pelo nome "<nome> Copy" (ou pelo ID novo) antes de renomear, e volte a original com `app.project.openSequence(id)`.
- **Restaurar de backup**: ler os clipes da sequência de backup e recolocar com `overwriteClip` + copiar Motion/Opacity por índice funciona; o in-point sai 1 frame antes, então acerte com `clip.inPoint = original.inPoint` depois. Clipe com áudio entra na A2: tire.
- **Regerar .mov com o mesmo nome** pode deixar o Premiere com cache velho (frame fantasma de outra mídia) e `changeMediaPath` no mesmo caminho chegou a sumir com o clipe da timeline. Para mídia que já estava em uso, gere com nome novo (`_v2`) e troque o clipe no mesmo lugar.
- `export_frame` do Bridge não desenhou mídia recém-importada; `qe...exportFramePNG(timecode, caminho)` desenhou, mas a **pasta precisa existir** (senão não salva nada, sem erro).
- Remotion: PNG com chunk de gama (print de tela) sai lavado no Chrome; converta pra JPG com ffmpeg antes de usar como `staticFile`.

## Mac bloqueado / tela apagada trava importação (25/11/2026, Leva 06 do cliente D, madrugada)
- Com o monitor dormindo, os `importFiles` do ExtendScript ficam presos: aparecem dezenas de janelas "Import Files" (352×134) e o Bridge para de responder, com o Premiere a ~6% de CPU. Diagnóstico sem permissão de acessibilidade: `CGWindowListCopyWindowInfo` (swift) lista as janelas do Premiere com o título.
- `caffeinate -u -t 2` (sinaliza atividade e acorda o monitor) destravou na primeira vez; deixe `caffeinate -d -i -u -t <s>` rodando a noite toda.
- Com a sessão BLOQUEADA (`CGSessionScreenIsLocked` = 1), mesmo acordando o monitor uma importação pode ficar presa indefinidamente. Antes de deixar rodando sozinho: peça ao Juliano para não bloquear a tela (ou desligar o bloqueio automático) e importe TODA a mídia do plano num único `importFiles` no começo, com ele ainda no Mac.
- **Correção (25/11, de manhã): a trava da 00:45 não era a tela, era um WebP com nome `.jpg`.** O Premiere não importa WebP; o `importFiles` abre aviso e para tudo (de madrugada, sem ninguém pra fechar). Imagem baixada da internet vem muito como WebP/PNG/GIF com extensão `.jpg`. **Antes de importar, rode `file -b` em toda mídia do plano** e converta o que não for JPEG/PNG de verdade com `sips -s format jpeg` (mesmo nome; original guardado em `99. Temp`). Na Leva 06 eram 17.
- **`$.evalFile(outro.jsx)` dentro de um script que declara `function main()`**: a declaração do arquivo carregado vence (o evalFile roda depois do hoisting) e o `main()` chamado é o DELE. Rodou a montagem inteira de novo por cima. Se for reaproveitar funções de outro script, defina o seu depois: `main = function(){...};`.
- **Rodar a mesma montagem duas vezes por cima** (overwrite no mesmo lugar) deixa lascas de 1 frame no fim de cada clipe de V4/V8/A2/A3 e duplica os marcadores. Limpeza: remover clipes com duração ≤ 1 frame (`remove(false,false)`) e marcadores repetidos (mesmo frame + nome).

## Aprendido em 25/11/2026 (comentários da apresentadora, Menopausa e 7 Mentiras)
- **PNG sem in/out apaga a faixa:** `place(track, png, a, b, null)` entra com a duração padrão do still (3600 s nas molduras) e o `overwriteClip` apagou todas as molduras da V8/V12 depois do ponto. Sempre passe `inPt=0` também em still. Se acontecer: o backup clonado antes do lote salva (renomeie a estragada, clone o backup com o nome original e confira o dump).
- **`replace_clip` (Bridge) come o vizinho:** ele recoloca a mídia nova com a duração inteira antes de aparar e apaga o clipe seguinte da faixa. Prefira remover + `place` + reaplicar efeito via QE (`addVideoEffect`) e copiar os valores.
- **PiP com Track Matte da deNoise:** a máscara (`Moldura PiP vertical - matte.png`) fica no CENTRO do quadro (x 1312–2528, altura toda); o Transform (posição 0,7734, escala 80) é que leva a apresentadora para a direita. Mídia que não é 3840×2160 não encaixa nesse esquema (o Transform trabalha no tamanho do arquivo). Para pôr outro vídeo no cartão da direita: gere um .mov 972×1728 com alfa de cantos arredondados (máscara recortada `crop=1216:2160:1312:0,scale=972:1728`, `alphamerge`, `-c:v png`) e coloque com Motion (0,7734; 0,5), borda na V12, sem matte.
- **ffmpeg com `-loop 1` numa imagem + `-shortest` não parou** e gerou 27 GB até encher o disco. Use `loop=-1:1:0` no filtro e `-t <duração>` na saída.
- **Ripple em todas as faixas por script:** fotografe todos os clipes antes (início, fim, in), depois remova os de dentro, apare os que cruzam e mova os de depois com `clip.move(Time)` em ordem crescente, conferindo o alvo (vinculados podem já ter andado). Clipe que atravessa o trecho inteiro (camada de ajuste) só perde `d` no fim. SFX que começa dentro do trecho e termina depois anda inteiro.
- **Marcador:** `m.start = segundos` (número) funciona; atribuir um `Time` montado por ticks quebrou o script.
- **`clone()` deixa o clone como sequência ativa:** rode `app.project.openSequence(id)` logo depois.
- **`\n` dentro de string em .jsx gerado por Python** vira quebra de linha real e dá "Unterminated string constant". Envolva o `main()` em try/catch devolvendo `e + e.line` para ver o erro.
- **.mogrt movido por `clip.move()` vira fantasma:** depois do ripple por script, um texto cliente B apareceu 12 s depois do próprio clipe, num ponto sem nenhum item (nem no QE). Desligar e religar o clipe não resolve. A saída é recriar o texto. Em ripple com .mogrt depois do corte, prefira recriar os textos a mover.
- **`seq.importMGT` entra com a duração inteira do .mogrt (120 s nos da cliente B)** e apaga o que vem depois na faixa antes de você aparar. Para recriar um .mogrt existente, use o `projectItem` do clipe original com `setInPoint/setOutPoint` + `overwriteClip` (como o `place`) e copie Graphic Parameters (`setValue(v,true)`), Motion, Opacity e os efeitos (Drop Shadow via QE; cor com `setColorValue`).
- **Frame exportado logo depois de criar .mogrt sai sem o texto** (o gráfico ainda está carregando). Exporte de novo antes de concluir que sumiu.

## Aprendido em 27/11/2026 (Leva 06 do cliente D, v02)
- **Aparar o começo de um clipe já na timeline, sem perder efeito nem keyframe:** `clip.start = novoTempo` corta a borda, mas mantém o `inPoint` antigo (o conteúdo "escorrega"). Em seguida, pegue o clipe de novo pela posição e some o delta: `clip.inPoint = inAntigo + delta`. O `end` não muda.
- **Trocar a mídia de vários clipes de uma vez:** `projectItem.changeMediaPath(novoCaminho, true)` com caminho DIFERENTE funciona e atualiza todos os clipes desse item (55 headlines trocadas sem erro). Com o mesmo caminho é que dá problema.
- **Bruto com faixa preta gravada (Cinematic Vlog da Sony, 2,35:1):** meça com `cropdetect` antes do face track e limite a escala/posição pela largura útil (na CCXP, 1632 de 2160).
- **A limpeza de disco apaga a `99. Temp`:** script ou plano que ainda vai ser usado não pode ficar só lá. Os da Leva 06 foram recuperados do .jsonl da sessão (Write).
- **`Leva 06 CCXP_v01` → `_v02`:** para fechar buracos que o Juliano deixou ao deletar, clone a sequência, apague tudo e recoloque V1/A1 com in/out nas posições novas (2 s entre vídeos); confira V1 e A1 contra o layout depois.
- **Rosto em bruto vertical girado (3840x2160 com rotação −90, ZV-E10 II):** a âncora vertical do Motion NÃO é o centro da imagem girada. Medido em 28/11: tela_y = Py·1920 + (y_fonte − 1380)·escala (x usa o centro normal, 1080). Calibre sempre com 2–3 frames exportados da timeline + detecção de rosto antes de mover o enquadramento por conta.
- **Vários projetos abertos:** dá para editar um projeto que não é o ativo por `app.projects[i]` (sequências, clipes, Motion, `importFiles`, `createCaptionTrack`). Efeito novo por QE (blur, Transform) só no ativo: aí é preciso `app.openDocument(caminho)` para trazer o projeto para frente.
- **Tela dividida com mídia vertical (1080x1920) a 100%:** centralizada em y 0,75 ela sobe até y=480 e cobre o apresentador. Use Crop Top = (960 − topo)/altura (25% nesse caso) ou alinhe a borda de cima em 960.

## Aprendido em 28/11/2026 (cliente B, prancha)
- **Track Matte Key entra antes do Transform** (QE `addVideoEffect` nessa ordem): a mascara recorta e depois encolhe. Para PiP, use matte de tela cheia (`Moldura PiP - matte cheio.png`), Transform neutro e encolha pelo **Motion** (que vem por ultimo): Scale 27,083 e Position (2935,5/3840; 508/2160) para a moldura horizontal do canto de cima a direita.
- `getVideoEffectByName('Gaussian Blur')` pega o plugin **Impact** (AE.Impact_Blur_FX). Use `'Gaussian Blur (Legacy)'` (AE.ADBE Gaussian Blur 2, 1a propriedade = Blurriness).
- `exportFramePNG` recebe **timecode** formatado: `t.getFormatted(seq.getSettings().videoFrameRate, seq.getSettings().videoDisplayFormat)`.
- B-roll de camera com audio por `overwriteClip`: trave as faixas de audio (`setLocked(1)`) antes; o audio cai numa faixa nova e sai com `stripAud`. A1 fica intacta.

- **30/11/2026:** a ferramenta `add_adjustment_layer` do Bridge NÃO cria camada de ajuste: importa um PNG transparente 1920×1080 (Transform nele não dá zoom). Camada de ajuste de verdade: importe o modelo do deCupagem (`~/Library/Application Support/deCupagem/camada-ajuste-<L>x<A>.prproj`) com `importFiles` → item `deCupagem Zoom <L>x<A>` (`isAdjustmentLayer()` true). `app.project.createNewSequence(nome,'')` usa o último preset sem abrir diálogo, mas pode estourar os 45 s do Bridge: confira depois.
- **01/12/2026:** `putMG`/`importMGT` no meio de uma faixa que ja tem textos depois **apaga os seguintes** (entra com a duracao do template). Para mexer em texto ja colocado: reposicione o clipe existente, ou recrie a faixa inteira em ordem de tempo a partir de um dump (texto em `Texto`.textEditValue, `Posicao`). Salve o dump antes.
- A `lib.jsx` define a funcao `T()`: nunca use `T` como nome de variavel nos scripts (sobrescreve e o `$.evalFile` falha com IOError).
- Lumetri por script: na camada de ajuste, `properties[14]` Temperature, `[19]` Exposure, `[21]` Highlights, `[23]` Whites (Basic Correction). Emoji colorido nao renderiza em `.mogrt` com Poppins: use PNG.

## Overlay ProRes 4444 do Remotion com alfa parcial (01/12/2026)
- Degradê transparente (radial-gradient com alfa) feito no Remotion quase some no Premiere, mesmo com o alfa certo no arquivo (conferido com ffmpeg `alphaextract`). Painel chapado com alfa ~0.92 aparece, mas mais claro (~60%). Para dar contraste a texto sobre imagem, use painel sólido, não degradê.
- Regerar o .mov com o mesmo nome + `refreshMedia()` nem sempre troca o quadro no Premiere (cache). Se o frame exportado não mudar, importe com nome novo (`_b`, `_c`) e recoloque.

## Desfazer pelo script e não apagar o que o Juliano mexeu (03/12/2026)
- **Antes de refazer um trecho, leia a timeline de novo e compare com o último dump seu.** Se algum clipe mudou de lugar, de duração, de velocidade ou sumiu, foi ele: não remova e recoloque o trecho; pergunte. No Ativacoes_v01 eu recoloquei o Marvel Day por cima da reorganização dele (velocidade e posição do carro) e perdi o trabalho.
- **`qe.project.undo()` / `qe.project.redo()` / `qe.project.undoStackIndex()` existem** e mexem no histórico do Premiere igual ao Cmd+Z. Para desfazer só o que um script seu fez: dê um undo de cada vez, leia o estado da faixa depois de cada um e pare no primeiro estado que bate com o de antes (pela contagem e pelos nomes dos clipes). Um `place()` gera uns 5 passos no histórico. Nunca dê undos em quantidade fixa.
- O autosave do projeto (`Adobe Premiere Pro Auto-Save/` ao lado do .prproj, lido com `dump_prproj.py`) serve para saber como estava antes, mas não guarda velocidade nem keyframe no dump.

## Vários projetos abertos (04/12/2026)
- Com mais de um `.prproj` aberto, o Bridge e o `app.project` ficam presos no primeiro (o `verify_premiere_connection` mostra esse), mesmo que o Juliano esteja trabalhando no outro. Liste `app.projects[i]` pelo `execute_extendscript` e trabalhe direto em `app.projects[i]` (sequência pelo `sequenceID`, import com `p.importFiles(paths,true,bin,false)`). A `lib.jsx` usa `app.project`, então não serve nesse caso sem adaptar.
- Vídeo de iPhone 3840×2160 com rotação −90 entra como 2160×3840: numa sequência 1080×1920, escala 50.

## Tirar o áudio do B-roll recém-colocado (04/12/2026, erro real)
- Remova **só os clipes de áudio na janela de tempo que você acabou de colocar** (start/end dentro do trecho), nunca por nome/regex na sequência inteira. Um `/^IMG_49\d\d\.MOV/` apagou dois áudios do Juliano (IMG_4904) na A1, fora do trecho.
- `setInPoint(t, 2)` (só áudio) + `overwriteClip` deixa o vídeo do item com in 0 e duração cheia: se precisar recolocar, use sempre mediaType **4** e coloque pela faixa de **vídeo** (entra V+A linkados), conferindo contra o autosave (`params.py`/`dump_prproj.py`).

## Nome repetido no projeto: buscar pelo caminho, nunca só pelo nome (04/12/2026)
Câmera e iPhone repetem nomes entre dias (C6244.MP4 da Quinta, da Spoiler Night e da Sexta no mesmo .prproj). Uma busca `find(rootItem, nome)` pega o primeiro que aparecer e coloca o arquivo do dia errado, sem dar erro: o sintoma é ponto de entrada 0 quando o pedido passava da duração do arquivo errado. Importe numa pasta própria do dia (`Dia 2 - SD Cinza`) e escolha o item por `getMediaPath()`. Depois de colocar, confira o caminho de cada clipe da janela.

## Colocar sem mexer na música (04/12/2026)
- `track.setLocked(1)` / `setLocked(0)` funciona (com `true` o script falhou). Com a A1 trancada, o áudio do take cai na A2; tranque A1 e A2 quando houver música nas duas. Limpe o áudio dos takes só na janela e só pelo nome, e compare o retrato do áudio antes e depois.
- Não mova clipe por script depois de colocar (`clip.move`): o Juliano viu a timeline "bugada". Coloque direto na posição final.
- `clip.start = t` desloca o trecho do bruto (o in pulou 0,8 s). Para corrigir uma ponta, tire e recoloque o clipe.

## Aprendido em 05/12/2026 (cliente E, sequência 59,94)
- `qe...exportFramePNG(t.getFormatted(videoFrameRate, videoDisplayFormat), ...)` numa sequência 59,94 exportou o frame no **dobro** do tempo pedido (pedi o frame 1150 e veio o ~2300). Funcionou passando metade dos frames. Confira sempre os frames exportados contra a legenda/conteúdo esperado.
- `importMGT` de `.mogrt` com texto: o parâmetro de texto (`Nome`, `Cargo`) é um JSON; troque o `"textEditValue":"..."` com regex e `setValue(json,true)`.
- **08/12/2026: `seq.clone()` não põe a cópia no fim de `app.project.sequences`.** Pegar `sequences[numSequences-1]` depois do clone pegou a ORIGINAL (renomeei e limpei a sequência do Juliano; a cópia intacta salvou). Depois do clone, ache a nova pelo ID: guarde os `sequenceID` de antes e pegue o que não estava na lista. Confira o nome e a contagem antes de limpar qualquer faixa.
- **10/12/2026:** `.jsx` lido por `$.evalFile` com caracteres fora do ASCII (ex. "Vídeos" no caminho) quebra os caminhos em silêncio: o `importFiles` devolve `true` e não importa nada. Escreva `í` no lugar do acento. Com vários projetos abertos, `app.project` vira o que estiver em foco na tela (outra sessão pode trocar): pegue o projeto em `app.projects[i]` pelo nome e chame `proj.openSequence(id)` para ativá-lo antes de cada lote.
- **10/12/2026:** bruto de iPhone 60 fps cria sequência com timebase quebrado (~59,98). `seq.getSettings()` → `videoFrameRate.ticks='4233600000'` → `setSettings` crava 60 fps, e o `decupagem.py jsx` monta no frame certo.

## Mover clipes já colocados (11/12/2026, GOAT Selecao)
- **Não use `trackItem.move()` para reorganizar uma sequência.** O dump pela API saiu certo, mas a sequência ficou dessincronizada: trechos vazios na timeline tocando no preview, e vice-versa. Para reorganizar, clone o backup, remova os clipes e coloque de novo com `overwriteClip` já nas posições novas.
- **Bruto de iPhone tem frame rate variável** (r_frame_rate 60, média ~59,97). Com `setInPoint` em segundos, metade dos clipes entrou 1 frame antes. Para corrigir depois de colocar: `trackItem.inPoint = Time(ticks exatos)` e `trackItem.outPoint = in + duração`. A posição não muda. Confira o in de cada clipe contra o backup, em ticks.

## Aprendido em 11/12/2026 (cliente F, v03)
- `qe.exportFramePNG(tempo, caminho)`: string de inteiro ("238") é lida como **frames**, não segundos; com decimal ("23.8") às vezes acerta e às vezes cai em outro ponto. Não confie no tempo: confira posição pelo dump da sequência e use o frame só para olhar o conteúdo.

## Aprendido em 15/12/2026 (cliente E, alterações da cliente)
- **Corte com ripple por script (remover + `clip.move`) não leva a faixa de legenda junto**: as legendas ficam todas fora de sincronia depois do primeiro corte. Antes de cortar fala numa sequência que tem legenda, avise o Juliano, ou desloque as legendas no XML do `.prproj` (ver 02/11/2026). Nunca entregue os cortes sem falar das legendas.
- **`clip.move()` e remover/recolocar clipes deixam as transições de áudio para trás (15/12/2026).** As transições da faixa (`track.transitions`) ficam no tempo antigo, no meio de outro clipe, e o áudio sai picotado (Constant Power de 4 frames no meio da palavra). Depois de qualquer move ou ripple por script, compare `track.transitions[i].start/end` com os cortes da A1: o que não estiver centrado num corte nem na ponta de um clipe é órfão. Prefira não mexer na A1 com transições; se precisar, avise que o crossfade tem de ser reaplicado.

## Aprendido em 15/12/2026 (cliente D, Doomsday v02)
- **Still por cima de still que já está na faixa come o vizinho:** colocar imagem com out = duração + 1 s e depois aparar `c.end` apaga 1 s do clipe seguinte da mesma faixa (Ultimato e Corpo Inteiro perderam 1 s). Para trocar um card no meio da faixa, coloque com o out exato ou recoloque o vizinho logo depois; sempre liste a faixa depois da troca.
- **Clone de sequência com trilha inserida no meio (QE `addTracks`) pode desalinhar os índices:** na cópia, o conteúdo acima de V3 desceu 2 trilhas no meio do trabalho (cards e B-roll novo caíram na mesma faixa). Depois de cada lote numa sequência clonada, liste `videoTracks[t].clips.numItems` por trilha e compare com o esperado; se mudou, limpe as faixas de cima e remonte a partir dos dados.

- **Regerar mídia com o mesmo nome (18/12/2026):** se o arquivo some e volta no mesmo caminho com o projeto aberto, o Premiere segue online mas desenha transparente. `changeMediaPath(mesmo caminho)` não resolve; aponte para uma cópia em outra pasta e volte para o caminho original (`changeMediaPath(copia,true)` e depois `changeMediaPath(original,true)`). Confira com `export_frame`.

## Palavra atrás do apresentador (18/12/2026, cliente G Aula 01)
- Recorte da pessoa: exporte o trecho da V1 pela própria sequência (`exportAsMediaDirect` com in/out) para a cor bater 100% com o Premiere, rode `VNGeneratePersonSegmentationRequest` (.accurate) quadro a quadro e junte com ffmpeg `alphamerge` (erosion + gblur 1,2) em ProRes 4444. Pilha: V1 vídeo, V2 palavra, V3 recorte. Script em Swift: `matte.swift` da sessão (AVAssetReader → PNG cinza).
- O preset `systempresets/4D584620_504D5846/Apple ProRes 422 HQ.epr` grava **MXF** mesmo com nome `.mov`: renomeie para `.mxf` e remuxe (`-c copy`) antes de abrir no AVFoundation.
- `exportAsMediaDirect` com in/out começa no frame `floor(in × fps)`: coloque o recorte nesse frame (com round fica 1 frame fora).

### Recorte (palavra atrás) com adjustment layer de cor (18/12/2026)
- Se a pessoa tem cor num **adjustment layer** (Lumetri) acima da V1, o recorte exportado só da V1 sai **sem a cor** e destoa. Exporte o trecho com a V1 **e** o adjustment ligados, e as faixas de cima (palavra, recorte antigo) desligadas: `track.setMute(1)` em `videoTracks[t]` antes do `exportAsMediaDirect`, e devolva o estado depois.
- Refaça o recorte sempre que o enquadramento da V1 mudar no trecho (zoom, anchor, rotação).
- In/out em `(frame+0.2)/fps` exporta exatamente de `frame` até `frameFim-1`.
- **Anchor no rosto**: `Anchor Point` é normalizado na imagem de origem (já girada); posição = onde o rosto deve cair na tela. Rosto por take: `ffmpeg select='not(mod(n,15))'` + `rostos.swift` (centro do retângulo do rosto).
- Escala com keyframes mas sem keys (`isTimeVarying()==true`, `getKeys()==null`) quebra `getValue()`: leia com `getValueAtTime`.

- **`place()` sem in-point apagava a faixa inteira depois do clipe (21/12/2026, vídeo de perfume).** Sem `setInPoint/setOutPoint`, o `overwriteClip` usa a duração inteira do item (still ou vídeo) e apaga o que vier depois na faixa; o `c.end` que apara em seguida não devolve o que foi apagado. Aconteceu com um MP4 (comeu o começo do still seguinte) e com um still recolocado (sumiu toda a V5 dali pra frente). Agora `place()` usa in 0 quando não recebe in-point. Depois de cada lote, sempre compare o dump de antes e depois da faixa inteira, não só do trecho mexido.
