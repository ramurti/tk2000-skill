#!/bin/bash
# O longplay do Sky Fox no TK2000 (3 min 30 s): um roteiro de teclas no emulador sem janela, gravado em vídeo
# e som e montado num MP4.
#
#     tools/sflongplay.sh [DISCO] [SAIDA.mp4]     (padrão: build/skyfox-tk.dsk, build/lp/skyfox-tk2000-longplay.mp4)
#
# Saem dois vídeos: SAIDA.mp4 (só a tela, 1120x768) e SAIDA-moldura.mp4 (1280x956: a tela no vidro do monitor da
# foto do emulador, ../emulador-tk2000/res/tk2000-frame.png, com o teclado, como a janela do emulador a mostra:
# vidro escuro, imagem com margem, a moldura por cima).
#
# Precisa do build/run-regs (o harness compilado com -DSHOW_REGS: comando em tools/harness/run.cpp) e do ffmpeg.
# O emulador é determinístico: as mesmas teclas dão sempre o mesmo jogo. Se o disco mudar (outro tempo de
# código), os abates podem mudar de hora: confira build/lp/video/cont.txt (tanques $B0FC, aviões do jogador
# $AC7E) e as capturas de cada segundo (build/lp/video/sN.ppm).
#
#   0-24 s     a abertura (o título a partir de ~3 s; a música começa em ~14 s); RETURN aos 24 s
#   27, 29     duas setas para a direita no menu: Plane Training 1; FIRE aos 33 s
#   36-46      o briefing (preto e branco), depois o mapa tático (colorido); FIRE aos 49 s: o tubo
#   53         FIRE: a decolagem; 65-73: H (míssil de calor) e FIRE; o avião inimigo cai aos ~70 s (o "piu" de cada
#              tiro e a explosão: src/tktiro.s)
#   75-80      de volta à base, o mapa; CTRL+R aos 80 s: a abertura de novo; RETURN aos 85 s
#   89         FIRE no menu (Tank Training 1); 92-101 o briefing; 102-105 o mapa
#   105-109    FIRE, seta para cima (lançamento baixo), FIRE: a decolagem
#   121-177    H e FIRE a cada 3 s: 6 tanques destruídos (136-175 s); um tanque acerta o avião (~185 s, tela vermelha)
#   186-210    na base: o mapa, S (placar) e R (relatório) em preto e branco, T (o mapa colorido)
set -e
cd "$(dirname "$0")/.."
DSK=${1:-build/skyfox-tk.dsk}
OUT=${2:-build/lp/skyfox-tk2000-longplay.mp4}
T=210
d=build/lp/video
mkdir -p "$d"
mis() { for t in "$@"; do printf -- '-k %s:0.2:h -k %s:0.2:fire -k %s:0.2:fire -k %s:0.2:fire ' \
	"$t" "$(echo "$t+0.6" | bc)" "$(echo "$t+1.5" | bc)" "$(echo "$t+2.2" | bc)"; done; }
K="-k 24:0.2:return -k 27:0.8:right -k 29:0.8:right -k 33:0.3:fire -k 49:0.3:fire -k 53:0.3:fire"
K="$K $(mis 65 68 71)"
K="$K -k 80:0.6:ctrl -k 80.2:0.2:r -k 85:0.2:return -k 89:0.5:fire -k 105:0.3:fire -k 107:0.6:up -k 109:0.3:fire"
K="$K $(mis $(seq 121 3 175))"
K="$K -k 194:0.2:s -k 199:0.2:r -k 204:0.2:t"
S=""; for t in $(seq 1 1 $T); do S="$S -s $t:$d/s$t.ppm"; done
./build/run-regs "$DSK" -t $T $K $S -m B0FC:1 -m AC7E:1 -V "$d/video.rgb" -a "0:$T:$d/som.wav" > "$d/log.txt"
grep -E "^t=|B0FC|AC7E" "$d/log.txt" | paste - - - | awk '{print $1, $(NF-2), $NF}' > "$d/cont.txt"
# o emulador entrega um pouco mais de amostras de som que 44.100 por segundo emulado: o som é esticado para
# durar o mesmo que o vídeo (31,25 quadros por segundo, um por passo de 32 ms do emulador)
N=$(python3 -c "import wave; print(wave.open('$d/som.wav').getnframes())")
ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 280x192 -r 31.25 -i "$d/video.rgb" -i "$d/som.wav" \
	-vf "scale=1120:768:flags=neighbor,fps=30" -af "asetrate=$((N / T)),aresample=44100" \
	-c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart "$OUT"
# com a moldura: vidro (16,20,18) na área transparente da foto (511,121 586x453), a imagem em 546,152 515x389
# somada à cor do vidro (o preto da imagem é o vidro), a foto por cima, tudo reduzido para 1280x956
FRAME=../emulador-tk2000/res/tk2000-frame.png
OUTM="${OUT%.mp4}-moldura.mp4"
ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 280x192 -r 31.25 -i "$d/video.rgb" -i "$d/som.wav" \
	-loop 1 -framerate 31.25 -i "$FRAME" -filter_complex "\
color=c=black:s=1600x1195:r=31.25,drawbox=x=511:y=121:w=586:h=453:color=0x101412:t=fill[g];\
[0:v]scale=515:389:flags=bilinear,lutrgb=r='min(val+16,255)':g='min(val+20,255)':b='min(val+18,255)'[p];\
[g][p]overlay=546:152:shortest=1[a];[a][2:v]overlay=0:0:shortest=1,scale=1280:956:flags=lanczos,fps=30,format=yuv420p[v];\
[1:a]asetrate=$((N / T)),aresample=44100[s]" -map "[v]" -map "[s]" \
	-c:v libx264 -crf 18 -preset slow -c:a aac -b:a 160k -movflags +faststart "$OUTM"
rm -f "$d/video.rgb"
echo "$OUT"
echo "$OUTM"
