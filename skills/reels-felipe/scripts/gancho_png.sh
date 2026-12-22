#!/bin/bash
# PNGs do gancho dos Reels do Felipe (padrão dez/2026): Inter Bold 150, caixa alta preta em caixa branca,
# centrado na linha da divisão (y=1920) de um quadro 2160x3840 transparente.
# uso: gancho_png.sh "<pasta da leva>" <prefixo> "LINHA 1" "LINHA 2" ...
#  -> <leva>/02. Brolls/Textos gancho/gancho_<prefixo>_01.png, _02.png ...  (no máximo ~20 caracteres por linha)
L="$1"; P="$2"; shift 2
D="$L/02. Brolls/Textos gancho"; mkdir -p "$D"
F="${INTER_BOLD:-$HOME/Library/Fonts/Inter-Bold.ttf}"
[ -f "$F" ] || { echo "Falta a Inter Bold em $F (ou defina INTER_BOLD com o caminho do .ttf)"; exit 1; }
i=1
for t in "$@"; do
  t2=$(printf '%s' "$t" | sed "s/'/\\\\'/g; s/:/\\\\:/g; s/%/\\\\%/g")
  ~/.local/bin/ffmpeg -v error -y -f lavfi -i "color=c=black@0.0:s=2160x3840,format=rgba" -frames:v 1 \
    -vf "drawtext=fontfile='$F':text='$t2':fontsize=150:fontcolor=black:box=1:boxcolor=white:boxborderw=45:x=(w-text_w)/2:y=1920-text_h/2" \
    "$D/gancho_${P}_$(printf %02d $i).png"
  i=$((i+1))
done
ls "$D" | grep "gancho_${P}_"
