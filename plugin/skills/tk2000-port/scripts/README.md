# Scripts

Copiados dos portes já terminados. As ferramentas **genéricas** rodam como estão; as
ferramentas **modelo** foram escritas para um jogo: copie-as para a pasta `tools/` (ou `src/`)
do projeto novo e adapte as partes específicas do jogo (nomes de arquivo, endereços, tabelas).
A docstring de cada arquivo diz o que ele faz e como rodá-lo.

## tk2000/ — o lado do TK2000 (todo porte)

| Arquivo | Tipo | O quê |
|---|---|---|
| `mkct2.py` | genérica | Fita `.ct2` de vários arquivos com partida automática: `mkct2.py prog.bin LOAD START NAME out.ct2 [extra.bin@ADDR ...]` |
| `ct2wav.py` | genérica | `.ct2` -> `.wav` para carregar num TK2000 de verdade com `LOADT` |
| `lz.py` | genérica | Pequeno compactador LZ (e o descompactador em Python); o descompactador 6502 é o `Unlz` em `apple/tk.s` |
| `mkdsk.py`, `boot.s` | genérica | Disco com partida automática para a interface de disco do TK2000 (`CALL 49408`): `mkdsk.py OUT.dsk PROGRAM.bin@ADDR START [HIGH.bin@ADDR]`; um carregador de ~500 bytes na trilha 0 lê o programa (a partir de `ADDR`) e a parte opcional sob a ROM (a partir de `$C200`+) das trilhas 1+, e depois salta para `START` (espera `src/boot.s`, `cfg/raw.cfg`, `build/`). Usado pelo Kung Fu Master (duas partes) e pelo Tennis (um arquivo em $4000) |
| `midi2tk.py` | modelo (Kung Fu) | Melodia MIDI de uma voz -> tabela de música para o bipe |
| `raw.cfg` | genérica | Configuração do ld65 para binários crus num `.org` |
| `harness/run.cpp` | genérica | Emulador sem janela (o harness): carrega um `.ct2` (ou dá partida num `.dsk`), teclas em tempos emulados, capturas de tela PPM, despejos e escritas de memória, WAV do áudio, `-V ARQ` grava o vídeo (um quadro RGB cru 280×192 a cada passo de 32 ms, para o ffmpeg); com `-DSHOW_REGS`, `-L ADDR,ADDR,...:ARQ` registra cada passagem por esses PCs (ciclo, PC e o endereço de volta na pilha: quem chamou); `-m` também mostra a memória quando para (`-b`, `-S`); com `-DSHOW_REGS`, cada captura diz a página mostrada (`pag N`) e `-F DE:ARQ` grava a página nova a cada troca de página (ciclo, página, 8K: o quadro completo); `-T TEMPO:TEXTO` digita um texto como o menu "Type" do emulador (`\n` = RETURN; os símbolos com o SHIFT certo; espera o programa estar lendo o teclado); com `-DSHOW_REGS`, `-H DE:ATE:ARQ` conta quantas vezes cada PC rodou entre dois tempos de CPU (compare duas execuções para achar o código de uma tecla) e `-W LO-HI:PCLO-PCHI:ARQ` registra cada escrita em LO-HI feita com o PC fora de PCLO-PCHI (quem escreve na tela além da rotina de desenho) (VisiCalc). Compila contra o `src/` do emulador (veja `references/ferramentas.md` §10) |
| `mkstart.py`, `start.s` | modelo (Enduro) | Tela inicial desenhada na partida a partir de uma fonte 5x7 (e uma 3x5) invertendo pares de pixels sobre o preto: título, teclas, uma opção trocada com uma tecla, créditos; ~600 bytes em vez de uma imagem compactada. O `mkstart.py` gera a fonte e os textos (`start.inc`) e um PNG de prévia; o `start.s` usa `FlipP`, `FillBlack`, `LineLo/LineHi` do porte |
| `harness/call.cpp` | genérica | Chama uma rotina de um binário no 6502 emulado e imprime registradores/memória (testes unitários do código que vai ser entregue) |

## atari/ — originais de Atari 2600 (ROM, disassembly ou fonte)

| Arquivo | Tipo | De onde | O quê |
|---|---|---|---|
| `vcs.py` | genérica | Pole Position / Tennis | Um pequeno Atari 2600 no py65 (CPU, TIA desenhando color clock a color clock, RIOT): cartuchos de 2K, 4K e 8K F8 (conferido: Tennis 2K e espelhado como 4K, Pole Position 8K), capturas de tela; ciclos do DEC abs corrigidos. Ajuste `ROM`/`SYM` no topo para o jogo novo |
| `dis2600.py` | modelo | Tennis | Disassembler que remonta idêntico (dasm); `--tk` gera a versão do TK2000 com o gancho. Escrito para uma ROM de 2K: para 4K mude as constantes de tamanho (`0x7FF`/`0x800` -> `0xFFF`/`0x1000`) |
| `coverage.py` | modelo | Tennis | Roda a ROM com entradas programadas, registra quais bytes rodam como código (alimenta o `dis2600.py`); máscara de 2K `0x7FF`, como acima |
| `tkcheck.py` | modelo | Tennis | Binário do TK2000 vs o cartucho no py65, mesmas entradas, compara as variáveis do original a cada quadro |
| `cost.py` | modelo | Tennis | Ciclos por quadro do programa do TK2000, posições dos checkpoints |
| `sndprev.py`, `soundcmp.py` | modelo | Tennis, Pole Position | Prévias em WAV do som da TIA do original e dos cliques do alto-falante do TK2000 |
| `pole2dasm.py` | modelo | Pole Position | Converte a sintaxe do montador da Atari de 1985 para a do dasm |
| `atari.py`, `scanlines.py` | modelo | River Raid | Executor de 2600 mais antigo; registro, linha a linha, do que o kernel escreve |
| `check_river.py` | modelo | River Raid | Uma rotina portada vs a original, saída por saída |
| `profile_labels.py` | modelo | Enduro | Ciclos por rotina (exclusivos e inclusivos) do programa inteiro ao longo de uma corrida, por rótulo (`.sym` do dasm + `-Ln` do ld65) |
| `sndfit.py`, `enduro_sound.s` | modelo | Enduro | Som de dois canais da TIA tocado continuamente por checkpoints temporizados (`SND`): o tocador 6502 e o ajustador que mede o tempo de cada checkpoint no py65, gera o `sndk.inc`, grava o alto-falante e imprime o erro de altura por categoria |
| `collcheck.py` | modelo | Enduro | Uma rotina reescrita contra a antiga (mantida sob `.ifdef`) em cada chamada de uma longa corrida: prova que uma otimização não muda nada |
| `calibrate.py`, `costcheck.py`, `profile.py`, `hotspots.py` | modelo | River Raid | Calibração do custo em ciclos (mínimos quadrados), custo estimado vs real, perfil |

## apple/ — discos de Apple II

Todos do Kung Fu Master; a ordem abaixo é a ordem do trabalho (`references/apple-ii.md` §9.2).

| Arquivo | Tipo | O quê |
|---|---|---|
| `dos33.py` | genérica | Catálogo DOS 3.3 e arquivos binários de um `.dsk` |
| `a2boot.py` | quase genérica | Um Apple II no py65 (64K, language card, Disk II com nibbles 6-e-2, teclado, paddles, botões) que dá partida no `.dsk`; teclas/joystick programados; registra os arquivos carregados, a E/S usada, os endereços executados por arquivo; retratos da memória |
| `sfboot.py` | quase genérica | Estudo de um disco **sem catálogo DOS 3.3** (crack ou carregador próprio): dá boot pelo `a2boot.py` e registra as trilhas lidas e quando, a E/S, a memória escrita (RAM principal, os dois bancos de `$D000` e `$E000-$FFFF` do language card), as páginas executadas, capturas das duas páginas hi-res a cada N ciclos; salva e continua de um estado (`-S`/`-L`); `-A` começa de um estado salvo do AppleWin; `-D 32` faz o disco girar na velocidade real (Sky Fox) |
| `awrun.py` | genérica | Roda um `.dsk` no AppleWin para Linux sem janela (Apple II+ de 64K) com teclas programadas; capturas das duas páginas hi-res, despejos de memória e o WAV do alto-falante ao longo do tempo. A referência de comportamento quando o Apple do py65 diverge; `--state` começa de um estado salvo; `--mb`: Mockingboard no slot 4 e o WAV dela (`mb.wav`, sem dispositivo de áudio) (Sky Fox); `--text`: a tela de texto como `.txt`/`.png` (sem ler as páginas hi-res, que atrasavam as teclas), `-K SEGUNDOS:TEXTO` digita um texto (VisiCalc). Precisa do `applewin-key.patch` |
| `a2text.py` | genérica | A tela de texto do Apple II (`$0400`, 40 × 24) como texto e imagem, com a fonte da ROM de vídeo do Apple II+ do AppleWin; inverso, piscando e normal (VisiCalc) |
| `loads.py` | quase genérica | Inventário das cargas de disco: para cada intervalo com o motor ligado, as trilhas, as faixas escritas (RAM, bancos do language card) e quem escreveu. Para jogos com carregador próprio que trocam pacotes durante o jogo (Sky Fox: uma trilha crua = 4K) |
| `usage.py` | genérica | Parte de um estado do AppleWin e marca cada byte lido, escrito ou executado (RAM, bancos 1 e 2 de `$D000`, `$E000-$FFFF`) e cada troca de banco do language card, sem contar as cargas de disco: diz se um jogo de 64K cabe no TK2000 (Sky Fox) |
| `areas.py` | genérica para jogos que carregam trilhas cruas | Num estado salvo do AppleWin, diz que trilha do disco está em cada área de 4K (RAM, bancos do language card), página n = setor 15-n: monta a tabela de pacotes por fase/cenário (Sky Fox) |
| `dispkg.py` | adaptar (tabela PKGS) | Desmonta pacotes de 4K gravados crus de trilhas (página n = setor 15-n) em fontes ca65 que remontam idênticos (`--check`), usando as marcas de execução do `usage.py` mais o rastreio do `disa2.py`; o `usage.py` marca todos os bytes de cada instrução, então o começo das instruções sai decodificando cada sequência marcada (Sky Fox) |
| `sfrelocs.py` | adaptar (tabelas do jogo) | A tabela de correções do Sky Fox para a troca `$4000`↔`$A000`: deslocamento de página, `$20` como índice, bytes altos, código dos buracos da tela, tabelas de figuras do banco 1 (modelo para outros jogos) |
| `sflockstep.py` | adaptar | Lockstep do original e do porte relocado a partir de um estado do AppleWin: traduz o estado (pilha, operandos reescritos, buracos), atravessa trechos trocados, confere PC e pilha a cada instrução, `-z`, `-w ADDR`; `-c NOME`: confere as cores da tela contra o esperado e lista as instruções que erram, `-S segundos` salva esperado/porte/diferenças; `-L NOME:T1,...` grava as telas do Apple e do porte lado a lado nesses instantes, e as duas telas em `.bin` (Sky Fox) |
| `ladofolha.py` | adaptar | Junta os pares lado a lado do `sflockstep -L` em folhas com título por par (`titulos.json`), N pares por folha (Sky Fox) |
| `spkclicks.py` | genérica (Apple de 64K) | Os cliques do alto-falante (`$C030`) do original a partir de um estado do AppleWin: ciclo e PC de cada um, o WAV (o cone troca de lado a cada clique) e um resumo por PC; `wav()` gera prévias a partir de listas de cliques (Sky Fox) |
| `sfmb.py` | adaptar | O jogo com uma Mockingboard C emulada no py65 (dois 6522 em `$C400`/`$C480`, temporizador 1 e interrupção, o barramento do AY pelo ORB): dá boot no disco e registra cada escrita nos AY e cada clique. A detecção da placa lê o contador do temporizador duas vezes: ele tem de estar correndo mesmo parado (Sky Fox) |
| `ay.py` | genérica | Um AY-3-8910 (tons, ruído, mixer, volume, envelope) que toca o registro do `sfmb.py` em WAV, por chip e por voz; as frequências conferem com o AppleWin (Sky Fox) |
| `mksom.py` | adaptar | Gera as tabelas e monta os sons refeitos para o alto-falante do TK2000: a turbina (`tksom.s`), a música (`tkmus.s`, as notas tiradas do registro do AY: a voz mais alta a cada momento) e os estalos (`tkestalo.s`) (Sky Fox) |
| `tksom.s`, `tkmus.s`, `tkestalo.s`, `tkzuum.s` (+ `tkzuumr.s`, `tkzuum.inc`), `tkdesenho.s` | modelo | Som num alto-falante de 1 bit sem folga de processador: uma amostra por chamada de um laço de espera (turbina: fase de 8 bits, volume pela largura do pulso, ruído LFSR); música com meio período contado em ciclos tocando uma fatia de cada quadro e adiantando o relógio pelo desenho; rajadas de cliques trocadas por um estalo, contando chamadas do motor de som; um laço de espera trocado por um som que gasta o mesmo tempo (o zuuum da corrida no tubo, dividido entre dois lugares livres); o som continuando durante um desenho, com ganchos numa rotina compartilhada ligados por uma marca só naquela chamada (Sky Fox) |
| `mkinstrucoes.py` | adaptar (nomes dos arquivos) | As instruções do jogador numa fonte só: junta `manual/INSTALACAO.md` (como pôr para rodar: emulador, SDisk II, disquete) e `manual/MANUAL.md` em `dist/INSTRUCOES.md` e num `.docx` fora do repositório para subir no Google Docs (python-docx; um markdown simples: títulos, listas, tabelas, imagens, citações) (Sky Fox) |
| `sfdemo.py` | adaptar | Teste de telas AppleWin x TK2000 sem casar tempo: cada tela do Apple (estados salvos, um por segundo) passa pela regra de cores do porte e é procurada entre os quadros do TK2000 (`run-regs -F`); diz idêntica ou quantos bytes diferem (Sky Fox) |
| `sflongplay.sh` | adaptar | Longplay em MP4 com som: um roteiro de teclas no harness (`-V` e `-a`), contadores do jogo e uma captura por segundo para conferir os abates, o som esticado para durar o mesmo que o vídeo e também na moldura do emulador (monitor e teclado) (Sky Fox) |
| `mksomtiro.py` | adaptar | Prévias de efeitos sonoros em rajada (ruído LFSR ou tom, o período subindo, como o `PlayBurst` do River Raid) inseridas numa gravação real do jogo nos ciclos dos eventos (`run-regs -L`), com o resto do som parado pelo tempo da rajada; recortes do original para comparar (Sky Fox) |
| `sfaflips.py` | adaptar | A partir de um estado do AppleWin, roda o Apple no py65 e grava a página nova a cada troca de página (o mesmo formato do `-F` do executor) |
| `sfcmpflips.py` | adaptar | Casa os quadros do Apple (`sfaflips.py`) com os do TK2000 (`-F`), byte a byte |
| `sfpixflips.py` | adaptar | O mesmo, por pixels: conta só as diferenças fora das bordas de cor (a 2 pixels de uma borda), para separar franjas de diferenças reais |
| `mkexplosao.py` | adaptar | Redesenha figuras (a explosão do Sky Fox) em pares de pontos do TK2000, como o FIREBALL do River Raid (`W` branco, `r` vermelho com o bit 7), com variantes e prévia sobre céu e chão; inclui a variante "a figura do original com o miolo fechado" |
| `execpcs.py` | genérica (com o `dispkg.py`) | Registra as instruções que o original executa, por unidade, a partir de um estado do AppleWin, sabendo que pacote está em cada área depois de cada carga: pontos de entrada para o desmontador (Sky Fox) |
| `mksfdisk.py` | adaptar | O disco do porte: trilhas dos pacotes com a versão TK2000 no mesmo lugar, e a memória de um estado salvo traduzida e lida por um carregador de boot com plano por setor (páginas zeradas, páginas lidas das trilhas dos pacotes, o resto em trilhas livres) (Sky Fox) |
| `mklayer.py` | adaptar | Monta a camada do TK2000 (código e dados que o porte acrescenta) e preenche cópias de dados originais (Sky Fox) |
| `sftaint.py` | genérica (Apple de 64K) | O `taint.py` partindo de um estado do AppleWin, com teclas/joystick e ignorando as cargas de disco: de onde vêm os bytes altos dos endereços montados em tempo de execução para `$4000-$5FFF`/`$A000-$BFFF`; `--cores`: de onde vêm os bytes de céu/chão/moldura escritos na tela, julgados quando a página aparece, com a unidade de cada origem anotada na hora da escrita (Sky Fox) |
| `sfcores.py` | adaptar (regra de cores do jogo) | A regra de cores de um porte de Apple II: troca que depende da coluna (o mesmo byte é outra cor na outra coluna), tipos de tela reconhecidos pela parte de baixo (cabine com máscara da janela, abertura, menu), letras redesenhadas sobre um fundo novo, julgamento adiado até a página aparecer; `swapbyte` troca ponto a ponto nas bordas da máscara sem tocar o branco (Sky Fox) |
| `mkcores.py` | adaptar | Junta os rastreios `sftaint --cores` numa lista por unidade (troca por maioria dos usos, bit 7 da moldura, conflitos) para a tabela de correções ; `FONTE` tira a fonte das letras das trocas (Sky Fox) |
| `tkvideo.s` | modelo | Preto e branco ($C051) nas telas de texto, trocado por uma tecla (CTRL+C, numa posição livre da tabela de teclas do jogo): um gancho no laço das telas escolhe o modo pela variável de tela do jogo; cores de volta em cada saída; o código na base da página da pilha; força a varredura do teclado a cada volta (Sky Fox) |
| `sfstream.py` | adaptar | Decodifica e recodifica imagens compactadas em fluxo (`$FE`, contagem, valor) com uma função de cor por célula, partindo repetições quando preciso (Sky Fox) |
| `sfrecolor.py` | genérica | Recolore uma figura ponto a ponto: lê a cor de cada ponto no Apple, troca por um mapa (ex.: violeta → ciano) e remonta os bytes do TK2000 escolhendo a paleta de cada byte; com o mapa "endereço do dado → posição na tela" medido no Apple, grava a figura nova para a tabela de correções (Sky Fox: o tanque do menu) |
| `awcmp.py` | genérica | Parte de um estado salvo do AppleWin, roda o Apple do py65 até o ciclo exato de outro estado salvo e lista o que difere (registradores, RAM, language card): acha o intervalo onde o py65 se separa do AppleWin (Sky Fox) |
| `applewin-key.patch` | genérica | Acrescenta ao servidor de depuração do AppleWin para Linux `/api/key?code=HEX` (aperta uma tecla) e `/api/snapshot?file=CAMINHO&at=CICLO` (salva o estado entre quadros no ciclo pedido), um joystick virtual `/api/joy?x=&y=&b0=&b1=` (sem controle conectado o sa2 lê os dois paddles como 255, joystick no canto), o `#include <cstdint>` que falta para o GCC 13 e a gravação do WAV da Mockingboard sem placa de som (`SA2_SO_MOCKINGBOARD=1` desliga o alto-falante, que tomava o único dispositivo do driver `dummy` do SDL; as amostras vão para o WAV antes de esperar o áudio) |
| `sheet.py` | genérica | Folha de contato das capturas do `awrun.py` (Sky Fox) |
| `disa2.py` | modelo | Disassembly ca65 dos arquivos (código = o executado + rastreio estático), bytes idênticos; `--tk` realocado, `--io` E/S do TK2000 alterada |
| `ctx.py` | genérica | Disassembly em volta de um endereço |
| `taint.py`, `candidates.py` | modelo | Rodam o jogo rastreando de onde veio cada byte: quais bytes montam endereços para as áreas que se mudam |
| `immscan.py` | genérica | Padrões `LDA #hi / STA` em código que nunca rodou (confira cada um pelo uso) |
| `records.py` | modelo | Decodifica a tabela de objetos de um jogo (exemplo de leitura das estruturas de dados de um jogo) |
| `relocs.py` | modelo | Toda mudança nos bytes do original: realocação, alterações de E/S, os ganchos das melhorias |
| `lockstep.py` | modelo | Original (com partida pelo disco) vs o porte, instrução por instrução, mesmas entradas (lockstep = execução lado a lado, passo a passo) |
| `mkimage.py` | modelo | Dá partida no disco até o início do jogo, pega a memória e os registradores, coloca a camada do TK2000 por cima, compacta os overlays sob a ROM, grava a imagem da fita |
| `tk.s` | modelo | A camada de hardware no endereço do antigo carregador: tabela de saltos, carregador de arquivos (descompacta), latch de teclado do Apple a partir da matriz, paddles/botões a partir de teclas, Start |
| `sfx.s` | modelo | Efeitos sonoros e música ligados a eventos do jogo, guardados sob a ROM |
| `tkview.py` | genérica | Uma tela hi-res de um despejo de memória como o Apple a mostra e como o TK2000 mostraria os mesmos bytes, lado a lado (Sky Fox) |
| `recolor.py` | genérica | Reescreve os bytes de uma tela do Apple para o TK2000 mostrar cores parecidas (verde -> verde, azul -> azul; violeta à escolha): prévia de remapeamento de cores (Sky Fox) |
| `hgr.py` | genérica | Páginas da tela de alta resolução (hi-res) do Apple num despejo de memória, como PNG |
