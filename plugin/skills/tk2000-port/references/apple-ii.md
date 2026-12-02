# Portando um jogo de Apple II (a partir de uma imagem .dsk)

Os números de seção (§n) são os do guia de porte original, mantidos para que as referências cruzadas funcionem: §1-5 `maquina.md`, §6 `fita-e-disco.md`, §7 `ritmo-de-quadros.md`, §8 e §15 `atari-2600.md`, §9 e §16 `apple-ii.md`, §10-13 `ferramentas.md`, §14 `a-partir-do-fonte.md`. As pastas de jogo citadas (como `kungfu-tk2000`) são projetos do autor, não publicados; as ferramentas reutilizáveis estão em `scripts/` da skill (veja `scripts/README.md`).

## 9. Portando um jogo de Apple II

Feito uma vez: Kung Fu Master (Data East 1985, Apple II pela Berkeley Softworks), a partir de
um `.dsk` DOS 3.3 crackeado, em um dia (09/11/2026), em `kungfu-tk2000` (o README dele
documenta o projeto; lições na §16). Abordagem: **rodar o código do original sem mudanças,
remontado para o mapa de memória do TK2000, com o hardware da Apple trocado por uma pequena
camada** (como a §8.3 para o 2600).

### 9.1 Diferenças que importam

- CPU, clock e a organização dos bytes da tela de alta resolução (hi-res) são os mesmos; a
  página 2 da hi-res fica em `$A000` em vez de `$4000` (realoque os endereços da página 2 e
  qualquer código/dado que more em `$A000-$BFFF` no Apple).
- As cores são diferentes (§3.2): os mesmos bytes mostram o laranja do Apple como vermelho no
  TK, o azul como ciano, o violeta como verde, o verde como azul. O dono do projeto aceitou a
  arte do jogo do jeito que sai (sem remapear).
  - **Remapear costuma ser barato** (Sky Fox, nov/2026): o verde do Apple (pixel em
    coluna ímpar, paleta 0) vira azul no TK2000 porque os pares do TK começam em x par; o azul do
    Apple (coluna par, paleta 1) vira ciano. Para o TK2000 mostrar a cor certa, troque os bytes
    de preenchimento: **verde no TK = os bytes do violeta do Apple** (`$55,$2A` na coluna par,
    ímpar), **azul no TK = os bytes do verde do Apple** (`$2A,$55`), ambos com bit 7 = 0. Como
    verde e azul estão **na mesma paleta** do TK2000, um chão verde sob um céu azul não tem
    conflito de cor no horizonte (no Apple eles estão em paletas diferentes). Laranja -> vermelho
    não precisa de troca (mesma posição, paleta 1). Violeta não existe no TK2000: é uma escolha
    (vermelho, ciano, azul...). Na prática: ache as constantes/tabelas de preenchimento do jogo
    (chão, céu, painéis) e troque-as; mostre ao dono do projeto o original, "mesmos bytes" e
    "bytes trocados" lado a lado antes de escolher. `scripts/apple/recolor.py` refaz uma tela
    inteira assim (pixel a pixel, paleta de cada byte por maioria) e `tkview.py` desenha as
    versões lado a lado: servem de prévia, não de implementação.
- Não há modo texto: as chaves de modo do Apple em `$C050-$C057` (texto/gráfico/misto/página)
  significam outras coisas aqui (`$C050/$C051` = cor/mono, `$C052/$C053/$C056/$C057` = fita).
  Troque-as por NOP e ligue cor ou mono você mesmo; uma tela de texto que o jogo desenha em
  hi-res fica melhor em mono (branco, sem franjas de cor).
- Não há o latch de teclado em `$C000`: monte um a partir da matriz (§4). Não há paddles nem
  porta de jogos: gere os valores dos paddles e os botões a partir de teclas.
- O alto-falante em `$C030` é o mesmo: código de bipe do Apple funciona como está (as
  temporizações em ciclos são as mesmas).
- Os pontos de entrada da ROM são completamente diferentes: qualquer chamada ao monitor ou ao
  Applesoft do Apple precisa ser trocada.
- Jogos de 64K podem usar a RAM sob a ROM (`$C05A/$C05B` aqui, não o `$C080-$C08F` da language
  card do Apple).
  - As escritas em `$C100-$FFFF` vão sempre para a RAM, com a ROM ligada ou não (o `$C05B` só
    muda as leituras). Um programa que não chama mais a ROM pode deixar a RAM ligada o tempo todo:
    as trocas de banco do original viram nada (VisiCalc: `BIT $C08A`/`LDA $C083,X` -> `$C05B`).
  - **Programas (não jogos) que usam a language card para dados** (VisiCalc, dez/2026): a rotina
    que leva endereços lógicos para o banco certo (`L47B4` no VisiCalc) vira um deslocamento de
    páginas para a RAM sob a ROM, mas procure o código que usa a mesma memória **sem** essa rotina
    (o índice das células do VisiCalc é escrito direto, e no Apple tinha limite em `$C000`).
    Ache-o com o `-W` do harness: as escritas na página 2 da hi-res (`$A000`) fora da rotina de
    desenho mostram quem escreve onde não devia.
- Disco: o TK2000 tem uma interface compatível com a Disk II (§6.5), mas o DOS/RWTS e o
  carregador do jogo têm de ser código do TK2000; fita também funciona (§6.2).

### 9.2 Passos que funcionaram (Kung Fu Master)

1. **Ler o disco.** `tools/dos33.py`: o catálogo DOS 3.3 e os arquivos binários (cabeçalho de
   4 bytes: endereço, tamanho). Kung Fu: arquivos A..O, carregados pelo nome pelo próprio
   carregador do crack em `$BB00` (A = letra do arquivo). Mapeie qual arquivo carrega onde e
   quando (uma tabela no README).
2. **Dar partida nele num pequeno Apple II.** `tools/a2boot.py`: py65 + 64K + language card +
   uma Disk II alimentada com nibbles 6-e-2 do `.dsk` + latch de teclado, paddles, botões; sem a
   ROM do monitor (`$D000+` lê como RTS). Teclas programadas e um joystick que anda e atira.
   Ele registra os setores e arquivos carregados, a E/S usada, e salva a memória no início do
   jogo (`*-start.bin`) e os endereços executados por arquivo (`*-code.txt`). Rode uma
   demonstração, um jogo e cada andar (`-p PC:ADDR:VALUE` altera o número do andar quando o
   código de preparação é alcançado), para ter cobertura.
3. **Fazer o disassembly.** `tools/disa2.py`: código = o executado + rastreio estático a partir
   dele, o resto `.byte`; E/S do Apple pelo nome; rótulos. `make check`: cada arquivo remonta
   em bytes idênticos.
4. **Realocar.** Troque as áreas de 8K: a página 2 do Apple (`$4000-$5FFF`) vai para
   `$A000-$BFFF`, o que o Apple tem em `$A000-$BFFF` (fim do código principal, os overlays, o
   carregador) vai para `$4000-$5FFF`. Os rótulos se mudam sozinhos; endereços **montados em
   tempo de execução** não, então encontre-os (todos em `tools/relocs.py`, cada um com um
   comentário):
   - deslocamentos de página: o jogo desenha na página 1 + `$20` para a página 2 (`$F4`): vira
     `$80`;
   - bytes altos em imediatos e tabelas: `tools/taint.py` roda o jogo rastreando de onde veio
     cada byte e informa as origens de cada acesso indireto às áreas trocadas;
     `tools/records.py` decodifica os registros de objetos do jogo (gráficos dos quadros,
     tratadores); `tools/immscan.py` lista os padrões `LDA #hi / STA` em código que nunca rodou:
     confira cada um pelo uso (vários "ponteiros" eram coordenadas ou padrões);
   - o gerador de números aleatórios lia bytes do próprio código do jogo, que a realocação
     muda: dê a ele uma cópia dos bytes originais.
5. **Conferir em lockstep** (execução lado a lado, passo a passo). `tools/lockstep.py` roda o
   original (com partida pelo disco) e o porte realocado instrução por instrução com a mesma
   entrada; ele para no primeiro PC ou byte de memória diferente. 0 diferenças na
   demonstração, no jogo e em todos os andares. Ele só prova os caminhos que percorreu: o SPACE
   do menu de opções nunca foi apertado ali e escondia ponteiros de texto não realocados (um
   travamento que o dono do projeto encontrou).
6. **Trocar o hardware** (`src/tk.s` em `$5B00`, onde ficava o carregador do Apple, para que os
   próprios `JSR $BB00` de carga de arquivo do jogo caiam nele depois da realocação): uma tabela
   de saltos para a qual as instruções de E/S do original são desviadas por padrão de bytes
   (`LDA $C000` -> `JSR KbdRead`, `LDA $C010` / `STA $C010` -> `JSR KbdStrobe`, `LDA $C061` ->
   `LDA btn0`, a rotina dos paddles -> `JMP Paddles`, chaves de modo -> NOPs):
   - **LoadFile**: os overlays e as imagens que o jogo carrega durante a partida ficam
     compactados com LZ (`tools/lz.py`) na RAM sob a ROM (`$C200-$FFFF`) e são descompactados
     quando pedidos;
   - **KbdRead**: um latch no estilo do Apple (código | `$80` até o strobe, uma tecla segura
     uma vez só) a partir de uma tabela de teclas da matriz; CTRL via `$C05F`;
   - **Paddles**: setas -> valores dos paddles, demorando tanto quanto o laço de temporização
     do original, para que a velocidade do jogo não mude; SPACE / Z = botões.
7. **Montar a imagem a partir do próprio início do original.** `tools/mkimage.py` dá partida no
   disco até o momento em que o jogo começa, pega aquela memória e os registradores, realoca,
   coloca o código do TK2000 por cima, compacta os overlays e a memória baixa (`$0000-$07FF`,
   usada pelo carregador da fita) e grava a fita (programa em `$0800-$9FFF` com a imagem de
   título em `$2000` aparecendo enquanto carrega, dados compactados em `$C200+`). `Start`
   descompacta a memória baixa, restaura os registradores e entra no jogo onde o carregador do
   Apple entrava.
8. **Testar no emulador de verdade, sem janela** (harness da §10): capturas de tela da
   demonstração, do menu, do jogo, e despejos de memória para o estado (vidas, energia, tempo,
   bits de direção).
9. **Melhorar, em pequenos passos que o dono do projeto aprova** (§16): menu, controles, sons,
   música, nunca morrer, uma versão em disco (§6.5).


### 9.3 O AppleWin como referência (Sky Fox, nov/2026)

O Apple II do py65 (`a2boot.py`) é o que permite o lockstep, mas pode errar (disco, temporização,
latch de teclado). Quando o original fizer algo estranho no py65 (travar, desenhar lixo), rode-o no
**AppleWin para Linux** antes de depurar o jogo: no Sky Fox o py65 travava 16 s depois da decolagem
e o AppleWin voou normalmente, o que provou que o defeito era do simulador.

- Fonte: https://github.com/onionmixer/AppleWin (versão do audetto com um servidor de depuração
  HTTP: `/api/info` nas portas 64501, `/api/registers` 64503, `/api/read?addr=HEX&len=256` 64504).
  Pacotes (Debian/Ubuntu/Mint): `ninja-build libncurses-dev libevdev-dev libsdl2-image-dev
  libslirp-dev libboost-program-options-dev libyaml-dev libminizip-dev libpcap-dev` (+ `libsdl2-dev`,
  `libgles-dev`, `cmake`, `xxd`). Compilar só o `sa2`:
  `git submodule update --init --recursive; git apply .../scripts/apple/applewin-key.patch;
  mkdir build; cd build; cmake -G Ninja -DBUILD_SA2=ON -DCMAKE_BUILD_TYPE=RELEASE ..; ninja sa2`
  (o alvo completo falha num teste; o patch põe o `<cstdint>` que falta no GCC 13).
- **Teclas**: no Linux o `KeybQueueKeypress` é um stub vazio; o teclado real é o
  `addKeyToBuffer` (`linux/keyboardbuffer.h`). O patch expõe `/api/key?code=HEX`.
  O crack do Sky Fox espera uma tecla no logotipo (`LDA $C000 / BPL`): o py65 passava direto
  porque o latch começa com uma tecla.
- `scripts/apple/awrun.py DISK.dsk OUT -t 200 -s 5 -k 8:sp --wav`: Apple II+ (`-r "Configuration.Apple2
  Type=1"`), `--headless --fixed-speed` (sem `--fixed-speed` ele corre à frente das capturas, e as
  consultas HTTP às vezes caem: repita-as), config própria (`-c`), capturas, despejos e o WAV
  do alto-falante (`--wav-speaker`: os sons originais para comparar com as opções do TK2000).
- **Estados salvos como ponto de partida** (`awrun.py --snap SEGUNDOS`, `sfboot.py -A`,
  `awcmp.py A.yaml B.yaml`): o py65 partindo de um estado do AppleWin fica **idêntico ciclo a
  ciclo** a ele (registradores, RAM, language card) em todo trecho sem leitura de disco. Nos trechos
  com leitura de disco os dois se separam, porque o disco do `a2boot.py` não tem a temporização do
  Disk II real (fase de rotação, tempo de passo da cabeça). No Sky Fox o jogo é determinístico, mas
  as cargas durante o voo dependem do tempo: do boot no py65 ele travava 16 s depois da decolagem;
  partindo do estado do AppleWin em 155 s ele voou normalmente. Lição: **para comparar com o
  original, comece do estado do AppleWin logo depois da última carga de disco**, não de um boot no
  py65. Um estado só pode ser carregado com o motor do disco desligado (escolha outro segundo).
  Atenção: uma janela do AppleWin aberta ocupa as portas 64501-64505 e as consultas vão para ela
  (o `awrun.py` recusa rodar nesse caso).
- **Joystick**: sem controle conectado, o `sa2` não tem `Paddle::instance` e lê os dois paddles
  como 255 (joystick no canto): menus guiados pelo joystick andam sozinhos (no Sky Fox o menu de
  cenários trocava sem parar). O patch põe um joystick virtual centrado, controlado por `/api/joy`
  (`awrun.py -j 30:x=255 -j 31:x=128 -j 40:b0=1 -j 41:b0=0`; o `awrun.py` espaça eventos seguidos
  em 0,3 s emulados, senão apertar e soltar caem no mesmo instante).
- Não substitui o py65: não há passo a passo controlado de fora, então o lockstep continua no py65.
  Use-o para saber o comportamento certo e para comparar a memória (código que o jogo reescreve
  difere por momento: compare páginas que ficam estáveis entre três despejos seguidos).

### 9.4 Lockstep a partir de estados do AppleWin (Sky Fox, nov/2026)

`scripts/apple/sflockstep.py` roda o original e o porte relocado lado a lado a partir de um estado
salvo do AppleWin (não do boot), com `sfrelocs.py` (a tabela de correções) e `dispkg.py --tk` (as
unidades na versão TK2000). Aprendido:
- **Traduza o estado, não só o código**: endereços de retorno na pilha (reconheça pelo JSR antes do
  endereço apontado), operandos que o jogo já reescreveu, e código que o jogo instalou em tempo de
  execução (os buracos da tela) também precisam do XOR `$E0`.
- **Confira o ponteiro da pilha a cada instrução**: um byte de código sobrescrito por um desenho com
  endereço não relocado aparece primeiro como pilha diferente, não como PC diferente.
- **A variável de página não é só somada**: o mesmo `$00/$20` serve de índice (`asl a` → `$00/$40`);
  com `$80` no TK2000, `lsr a` dá o mesmo; dois `adc $20` viram `nop / adc tabela,x`.
- **Nas áreas de tela, código só nos buracos**: o rastreio estático do desmontador toma bytes de
  imagem por código e "reloca" figuras (`disa2.disassemble(..., allow=)`).
- **Figuras podem apontar para dentro de tabelas** (uma "figura" desenhava os bytes da própria tabela de
  ponteiros): ao relocar a tabela, aponte essa figura para uma cópia dos bytes originais.
- **Varra o disco pelo padrão, não espere o lockstep**: `lda #hi / sta $31`, `lda #hi / sta operando`,
  `adc #$20` depois da tabela de linhas: cada padrão achado uma vez costuma ter vários irmãos.
- Código que não rodou nas medições fica como dado e não é relocado: o lockstep o encontra quando
  roda; acrescente o endereço como ponto de entrada (`dispkg.SEEDS`).

### 9.4b Lockstep de um programa (VisiCalc, dez/2026)

Um programa (planilha, editor) não tem quadros: compare **a cada espera por tecla**, não a cada
instrução (`scripts/apple/vclockstep.py`).
- **Comece os dois da partida a frio**, com a memória do estado do AppleWin, em vez de traduzir um
  estado parado: o porte recebe os bytes que ele mudou e a sua camada; todo o resto é igual.
- **Iguale o que o hardware decide**: o VisiCalc mede a memória na partida, e o Apple de 64K e o
  TK2000 dão topos diferentes (as células iriam para endereços diferentes desde a primeira). Troque o
  teste de memória do Apple pelo topo do porte e as estruturas ficam iguais por endereço lógico.
- **Compare a sequência de PCs só dentro do código do programa**, fora das rotinas que o porte trocou
  (tela, teclado, bancos): o porte roda muito código a mais (desenho, matriz do teclado) e isso não
  conta. Registradores depois de uma rotina trocada podem diferir (endereços de tela).
- **Uma versão do porte com a largura do original** (40 colunas, por uma opção de montagem) deixa
  comparar a tela caractere a caractere; a largura de verdade (56) se confere no emulador, comparando
  as estruturas de dados (que não dependem da tela) com as do Apple (`sheetcmp.py`).
- **Ponteiros traduzidos**: o byte alto de um ponteiro depois da rotina de bancos é diferente nos dois
  (language card x RAM sob a ROM); conte como igual quando é a mesma página lógica.
- **Prove que acha diferenças**: mude um byte só no porte (`-p`) e veja o lockstep parar; um teste
  que nunca falha pode não estar comparando nada.
- **Teclas no lockstep**: no porte, segure a tecla na matriz até ela entrar na fila; o Apple recebe o
  código no latch na mesma chamada da leitura do teclado (conte as chamadas; cuidado com o erro de
  um: a tecla entra na chamada em que foi apertada).
- **Dê tempo ao programa entre as teclas** (`-w N`): o VisiCalc só desenha o eco da linha de
  edição quando o usuário demora; com a tecla entregue na primeira leitura do teclado, os dois lados
  nunca desenham aquilo e a comparação da tela no ponto de espera não vê. Espere N leituras sem
  tecla e compare a tela também na leitura em que a tecla entra.
- **Disco no lockstep** (`disk2.py`, `-D`): a mesma Disk II (nibbles, com gravação, sem tempo) nos
  dois lados e **no mesmo slot** (o do TK2000, 1; o Apple do py65 não tem ROM, o slot é só um
  número): o slot guardado na memória (`$05F8`, o bloco de parâmetros) fica igual e não precisa de
  exceção. Ponha a ROM de partida da interface em `$C100` dos dois (programas conferem a assinatura
  da Disk II ali). No fim, compare as imagens decodificadas dos dois; e rode os mesmos comandos no
  emulador de verdade (com o `-D` do harness): a imagem dele, setor a setor, deve ser idêntica à do
  Apple (VisiCalc: idêntica nos 140K, depois de formatar, gravar, DIF e apagar).
- **Registradores de rotinas trocadas guardados na memória**: um valor de X que sobra da troca de
  banco do Apple (que o porte não roda) e é guardado por uma rotina genérica aparece como
  diferença de memória; confira de onde vem (registre o último PC que mudou o registrador) antes
  de pôr o byte na lista dos ignorados.

### 9.5 Do lockstep ao disco que roda no TK2000 (Sky Fox, nov/2026)

- **Cobertura por fase**: código que só roda numa fase não medida fica como dado e não é relocado.
  `scripts/apple/execpcs.py` registra as instruções executadas por unidade a partir de estados do
  AppleWin, reconhecendo o pacote de cada área depois de cada carga; use como pontos de entrada.
  O desmontador aceita o trecho reto de um ponto de entrada dado, mesmo se um desvio dele for ruim.
- **Parâmetros embutidos depois do JSR** (a sub-rotina tira o retorno da pilha): ensine o tamanho ao
  desmontador (fixo ou lido dos próprios bytes, ex.: um texto com o tamanho na frente).
- **Código guardado como dado**: trechos copiados para outro endereço antes de rodar, e código de
  buraco embutido em imagens (a rotina de figuras copia linhas inteiras, buracos inclusive): varra os
  dados atrás de trechos que decodificam limpo até um JMP para um buraco e reloque-os.
- **O carregador do jogo grava as páginas onde o Apple as quer**: no TK2000 o destino das páginas
  `$40-$5F`/`$A0-$BF` também troca; desvie o `sta` do ponteiro de destino para a camada.
- **Leitura de E/S sem dispositivo dá `$FF` no emulador**: botões do Apple "sempre apertados" e o
  temporizador do joystick que não termina travam o jogo; dê ao porte uma entrada neutra na camada
  antes de escolher os controles.
- **Controles pelo teclado do TK2000** (Sky Fox): troque cada leitura de `$C000`/`$C061`/`$C062`
  por `jsr` para a camada (mesmo tamanho; a rotina varre a matriz e devolve A ou os flags do BIT).
  Faça primeiro um teste rápido com todas as linhas (KBOUT = `$FF`): os laços de espera do jogo
  leem o teclado milhares de vezes e uma varredura completa a cada leitura os deixaria lentos.
  Joystick analógico pelas setas em rampa (o dono do projeto escolheu entre tudo-ou-nada, rampa e
  meio/inteiro com SHIFT); o menu precisa da seta segurada ~1 s.
- O lockstep não roda as cargas no porte: um erro no destino das páginas ou no carregador só aparece
  no emulador do TK2000 (harness com ponto de parada por PC e vigia de byte).

### 9.6 Cores e código não medido (Sky Fox, nov/2026)

- **Trocar cores de Apple no TK2000 depende da coluna.** Os padrões de preenchimento do Apple
  (céu `$D5`/`$AA`, chão `$2A`/`$55`) saem ciano e azul no TK2000 (pares de pontos contados de x = 0,
  paleta do byte da esquerda). Para céu azul e chão verde: pares `$D5`→`$2A`, `$2A`→`$55`; ímpares
  `$AA`→`$55`, `$55`→`$2A`. O mesmo valor na outra coluna é outra cor (o vermelho do logo é `$AA` nas
  pares): uma troca só pelo valor estraga o vermelho (vira verde) e parece "recorte".
- **Onde trocar**: por tipo de tela, reconhecido pela parte de baixo (painel do voo, rodapé do
  título, textos do menu); na cabine, só dentro de uma máscara da janela. Desligar o bit 7 dos bytes
  preto/branco logo à esquerda da janela tira os "degraus" ciano da moldura.
- **De onde vêm os bytes**: rastreio de origem (`sftaint.py --cores`) julgando cada escrita só
  quando a página aparece (a escondida ainda está sendo desenhada: o painel que diz o tipo da tela
  pode vir depois) e anotando a unidade da origem **na hora da escrita** (as cargas trocam o pacote
  do endereço no meio do trecho). Decidir por maioria dos usos (≥ 60%): bordas de máscara e colunas
  trocadas de vez em quando fazem quase todo byte ter algum uso "fora". Imediatos reescritos pelo
  próprio jogo (cor alternada por coluna) existem: comparar com o valor do disco, não o de agora.
- **Conferência de cores no lockstep** (`sflockstep.py -c`): cada byte escrito na tela do porte contra
  o esperado; começar com as telas já traduzidas (o estado do AppleWin só bate em parte com a tela
  traduzida do disco); "mistura" (figura sobre fundo trocado) não é erro.
- **Uma figura que some no fundo** (o violeta do Apple sai verde no TK2000, sobre o chão verde): não
  troque byte a byte (os bytes da borda misturam figura e fundo: sai bloco ou franja colorida);
  recolora ponto a ponto e remonte os bytes (`sfrecolor.py`), achando os dados pela rotina que copia
  a figura para a tela (anotar origem → posição na tela) e mostrando as opções ao dono do projeto.
- **Imagens compactadas** (`$FE`, contagem, valor): a marca e a contagem nunca são cores; mais simples
  refazer a imagem inteira com a regra de cores (`sfstream.py`), cabendo no mesmo espaço.
- **Código que nenhuma medição executou fica sem relocar e trava o jogo** (Sky Fox: uma rotina do rB0
  chamada de um buraco da tela, só no jogo pelo menu). Faça o desmontador seguir os JSR/JMP de uma
  unidade para as sempre residentes, inclusive os do código dos buracos (relocado à parte), como
  pontos de entrada. Uma mudança de ritmo (ex.: varrer o teclado menos vezes) pode expor um defeito
  assim: é o caminho, não o ritmo. O executor sem janela tem `-b LO-HI` (parar numa faixa) e `-S VAL`
  (parar quando a pilha passa de VAL) para achar a entrada no lixo.
- **Bordas de uma máscara: troque ponto a ponto, não byte a byte.** Os bytes da moldura da janela
  misturam o branco da moldura com um pedaço de céu ou chão; uma troca só dos bytes inteiros deixa
  "quadradinhos" da cor antiga ao longo da borda. `sfcores.swapbyte(v, coluna)` move só os pontos de
  cor isolados (azul do Apple: paleta 1, x par → azul do TK2000: paleta 0, x ímpar; verde do Apple:
  paleta 0, x ímpar → x par) e mantém os brancos; vale dentro da máscara e nos bytes encostados nela.
- **Um remendo de cor nunca toca bytes de instrução**, só o operando dos imediatos
  (`disa2.INSTR`): uma troca mais larga (ponto a ponto) passou a pegar opcodes e endereços que por
  acaso valiam `$2A`/`$55`, e o lockstep divergiu em 0,35 s.
- **Som por IRQ da Mockingboard**: o motor de som do Sky Fox só tem um endereço de rotina preenchido
  pela interrupção da placa; sem ela, um `JSR` aponta para si mesmo e a pilha estoura (o jogo trava
  só no Plane Training). Preencha o operando no disco até refazer o som (`sfrelocs.CODE`).
- **O lockstep não passa pelo carregador do TK2000**: ele monta as unidades direto na memória, então
  um defeito no mapeamento de páginas da camada (`TKDEST`: um `bcc` que nunca saltava mandava páginas
  de figura para cima de outra unidade) só aparece no emulador. Rode cada cenário também no emulador
  de verdade.
- **Rastreie também os lançamentos**: cada caminho de desenho (o céu pintado no lançamento alto) só
  entra nas trocas se algum rastreio de cores o executou; parta de estados do AppleWin de cada um.
- **Meça cada cenário com todas as teclas antes de entregar**: `execpcs.py` a partir do voo de cada
  um dos cenários do menu (estados do AppleWin), 2 minutos apertando cada tecla e arma, mais um
  trecho de ser abatido; os PCs viram pontos de entrada do desmontador. No Sky Fox isso achou código
  sem realocar em 5 unidades (chamadas para `$4000-$5FFF` em trechos que nenhuma medição tinha
  visto). Os estados do AppleWin ao longo do menu não se repetem exatamente (o tempo do joystick
  varia): confira pela captura que o cenário é o esperado.
- **Caminhos raros por um byte da memória**: para chegar ao fim de jogo, ache o contador de vidas
  comparando a memória antes e depois de uma morte (inclua os buracos da tela: o Sky Fox guarda
  variáveis lá) e mude-o no estado salvo (`execpcs.py`/`sflockstep.py -p ADDR=VAL`; no executor sem
  janela `-w T:ADDR:VAL`). `awrun.py --state` começa o AppleWin de um estado salvo, sem passar pelo menu.
- **Tabelas de modelos de código de buraco** que o jogo copia de volta para a tela num caminho raro
  (o Restart do Sky Fox recopia os 64 buracos da página 2 a partir de dados do t32) precisam da mesma
  conversão dos buracos residentes; sem ela o código desenha na área trocada e trava longe dali. Para
  achar quem estraga um byte no lockstep: vigie as escritas do porte nele (não as do Apple) e
  confira que a execução passou do ponto da divergência.
- **Uma imagem redesenhada num caminho raro** (a abertura depois do Restart) precisa do mesmo
  rastreio de cores dos outros: rastreie a partir desse caminho e deixe o rastreio decidir só as
  unidades que só ele usa (as da abertura); para texto recolorido com contexto (letras brancas sobre
  um fundo novo) guarde o byte esperado por destino e aplique-o só em cópias diretas. Bytes de
  imagem que misturam duas paletas não têm troca certa: o jeito como o próprio jogo compõe a cena
  (fundo já convertido, figura por cima com máscara) é uma boa referência.
- **A camada que varre o teclado só de vez em quando** guarda a última tecla durante uma carga de
  disco (ninguém lê): force uma varredura depois de cada carga, senão um FIRE de antes da carga é
  lido como novo.
- **Telas lado a lado no mesmo instante** (`sflockstep.py -L`, `ladofolha.py`) acham o que os
  rastreios não cobriram: uma faixa panorâmica (as montanhas do voo baixo) só tinha os bytes de céu
  dos rumos já voados; um rastreio numa volta inteira (360°) recoloriu o resto. Comece o lockstep
  antes de a tela ser desenhada: partindo do meio do voo, partes desenhadas uma vez só (o painel)
  vêm do estado salvo sem conversão e parecem defeitos.
- **Uma inversão de pontos que troca duas cores no Apple** (os anéis do tubo do Sky Fox: `eor #$FF`,
  violeta <-> verde, e preto <-> branco no mesmo laço) não tem equivalente no TK2000 quando as duas cores
  escolhidas são os mesmos pontos com paletas diferentes (ciano e verde): troque a instrução por um `jsr` para
  a camada, que inverte preto/branco e só troca o bit 7 nos bytes de cor. Numa imagem comprimida em
  repetições, recolorir por célula pode partir repetições e mudar o tamanho do fluxo (o lockstep diverge):
  decida cada repetição de uma vez.
- **Um rastreio novo pode mexer no que já estava conferido**: limite-o às unidades do defeito (no Sky Fox,
  `mkcores.SO`) e compare as telas lado a lado de antes e de depois, ponto a ponto, em todos os caminhos.

### 9.6b Letras e telas de texto (Sky Fox, nov/2026)

- **A fonte não pode entrar na troca de cores.** As telas do computador da base têm o painel da cabine
  embaixo, então o reconhecimento por tipo de tela as tomou por "cabine". Os pontos soltos das letras,
  desenhados dentro da janela, foram confundidos com céu/chão e 62 bytes da fonte foram trocados
  ("Tank" saía "Tam%"). A conferência de cores classificava isso como "mistura" e não acusava. Achado
  renderizando a tela do porte em preto e branco (`bits` direto, sem cor): as letras erradas saltam à
  vista. Exclua as faixas da fonte (`mkcores.FONTE`).
- **Letras finas no TK2000 saem coloridas.** O branco exige os dois pontos de um par fixo, a partir de
  x = 0; no Apple, quaisquer dois pontos vizinhos formam branco. Nenhuma cor do TK2000 é flexível como
  esse branco: uma letra de uma cor só também exige a fonte redesenhada em pares, em duas versões (coluna
  par e ímpar). O que funcionou foi o modo preto e branco (`$C051`) só nas telas de texto, trocado por
  uma tecla (`scripts/apple/tkvideo.s`): três modos (texto em P&B, tudo em P&B, tudo colorido),
  oferecidos como opções ao dono do projeto, que pediu as três numa tecla.
- **Onde ligar o modo:** um `bit $C057` (HIRES do Apple, inútil no TK2000) no laço das telas vira
  `jsr`. A variável de tela do jogo diz qual é a tela. Cada saída do laço (lançamento, abertura, Restart)
  precisa devolver `$C050`: teste cada uma no emulador, porque uma esquecida deixa a tela seguinte em
  preto e branco.
- **Uma tecla nova:** uma posição livre da tabela de teclas do próprio jogo (tecla + endereço de
  despacho) evita mexer na camada de teclado. Cuidado com as passagens de realocação que rodam depois
  das trocas de código (a lista `HI` de bytes altos desfazia a troca). Se o laço for lento (0,14 s por
  volta), force a varredura (`SCNT = 1`) a cada volta, senão um toque curto se perde.
- **Memória livre de verdade é rara:** bytes que nenhuma medição tocou podem ser código raro (marcado
  "rastreado") ou destino de cargas. A base da página da pilha serviu: o jogo começa em `$01FF` e
  nenhuma medição passou de `$01EE`; o código vai no disco junto com a página da pilha.

### 9.6b2 Telas de texto de várias larguras (VisiCalc, dez/2026)

- **O TK2000 não tem modo texto**: a tela de texto do porte é desenhada na hi-res, então a largura e
  as cores das letras são escolhas do porte (branco no preto é só uma fonte; preto no branco é a mesma
  fonte invertida, sem custo). Mostre a mesma tela em cada largura ao dono do projeto antes: no
  VisiCalc ele viu 40, 56 e 70 colunas e tirou a de 70 (fonte de 4 pontos, difícil de ler).
- **Medidas (VisiCalc, tela inteira, 1,02 MHz):** 40 colunas com a fonte do Apple, um caractere por
  byte: 0,19 s; 56 (5 pontos, 7 caracteres = 5 bytes, tabelas de deslocamento): 0,31 s; 70 (4
  pontos, 7 = 4 bytes): 0,36 s. Rotinas desenroladas por grupo de 7 caracteres: ~1K cada.
- **Uma fonte montada na troca**: guarde cada fonte compacta (as 64 letras do Apple, 8 linhas de 64
  bytes) e monte, ao trocar a largura, a tabela de 8 × 256 indexada pelo código de tela (`$00-$7F`
  invertidos). Uma tabela de 2K para todas as larguras; a montagem leva ~53 mil ciclos.
- **As linhas do buffer com a largura da tela** (`TXTLO`/`TXTHI` na RAM, refeitas na troca): o
  programa calcula o endereço da linha pela tabela, e ferramentas que leem a tela (o lockstep)
  também devem ler por ela.
- **Trocar a largura com o programa rodando** (VisiCalc): mudar as variáveis de largura dele, limpar
  o buffer, refazer a janela pela rotina que o próprio programa usa (`L60EC`, como no `/W1`) e
  chamar o redesenho completo (`L3968`, com as linhas de estado); depois entregar um ESC, que na
  espera de comando redesenha a linha de mensagem.
- **Uma tecla só na espera de comando, sem estragar o lockstep**: troque um `JSR` do laço de espera
  de comando por um `JSR` da camada que marca "pronto" e salta para a rotina original (a sequência de
  PCs do programa não muda); a leitura do teclado desmarca a cada outra tecla. A tecla nova vale só
  com a marca; fora dela, vai ao programa como no original (o lockstep com a tecla numa entrada e
  num menu confirma que nada muda).
- **`$0600-$07FF` livre no VisiCalc**: a RWTS dele usa `$0478`, `$04F8` (indexados pelo slot) e
  `$05F8`; a partida da ROM do TK2000 zera `$0400-$04FF`. Uma fonte de 512 bytes foi para `$0600`,
  copiada pela partida do porte.

### 9.6c Teste final das teclas: o código que nenhuma medição executou (Sky Fox, nov/2026)

O lockstep só prova os caminhos que percorre. Um teste no emulador do TK2000, tecla por tecla e
situação por situação, achou quatro defeitos, três deles em código que nunca rodou nas medições.
Esse código foi desmontado como dados e, por isso, não foi relocado:
- **CTRL+P e CTRL+S** só aparecem pela tabela de teclas, e nenhuma medição os apertou. O CTRL+P com o
  piloto automático saltava para um endereço do Apple (`jsr $5E78` em vez de `$BE78`) e travava. O
  CTRL+S escrevia em `$45F8` em vez de `$A5F8`. Corrija semeando os destinos das tabelas de teclas e os
  desvios deles (`dispkg.SEEDS`). Para provar, use `sflockstep -k 3:^P` (CTRL+letra) e `-k 3:esc`.
- **Tabelas de entrada** (`jmp, jmp, ...` no começo dos pacotes): semeie os destinos **e as posições
  dos próprios `jmp`**; semear só o destino deixa o `jmp` como dado. Depois procure, no código alcançado
  só pelo rastreio, imediatos com cara de ponteiro (`#$40-$5F`, `#$A0-$BF` antes de `sta $31` ou
  `ldy #hi / jsr`) e ponha os bytes altos na lista `HI`.
- **Código que carrega trilhas que nenhuma medição leu** (o minijogo escondido do Sky Fox, na trilha 34)
  não está no disco do porte. Pergunte ao dono do projeto se porta ou desativa: aqui, desativado,
  tirando a tecla da tabela.
- **Toques curtos perdidos:** se a camada só varre o teclado a cada N leituras e o laço é lento
  (~120 ms), outras leituras do laço gastam a varredura pedida. Faça o gancho do laço varrer ele mesmo,
  a cada volta.
- Nem toda tecla "sem efeito" é defeito: veja a tabela de teclas do original. Por exemplo, Esc não
  existe em voo, e a velocidade é ignorada durante a decolagem automática.
- **Um caminho por opção de menu (o teste dos 15 cenários):** cada cenário tem a sua rotina de
  preparação, escolhida por um `jmp` indireto numa tabela indexada pelo número do cenário. Só a dos
  treinos tinha rodado nas medições; as das invasões ficaram como dados e gravavam no endereço do
  Apple. Uma dessas gravações (`0` num `$5xxx`) caía em código do porte e virava `BRK`, e o vetor
  `$FFFE` levava a uma rotina qualquer: congelamento depois da decolagem, ou travamento na leitura do
  disco. Sinais disso: o briefing mostra números errados (00 naves-mãe). Procure tabelas indexadas por
  cada variável de menu e semeie todos os destinos. Para testar cada opção, não dependa dos toques no
  menu (o passo é irregular): grave o índice na memória antes do FIRE (`run-regs -w T:ENDEREÇO:VALOR`)
  e confira cada uma em lockstep até o voo.

### 9.6d Telas comparadas quadro a quadro e figuras desenhadas com ORA (Sky Fox, nov/2026)

**Comparar as telas dos dois emuladores sem casar o tempo.** A demonstração não depende de teclas, então cada
tela do Apple tem de aparecer no TK2000; as cargas de disco fazem o tempo divergir (ali, 50,85 s constantes).
- **Não leia a memória do AppleWin com ele rodando** (`awrun.py --mem`: 240 consultas HTTP): as páginas saem
  misturadas de vários quadros e nada casa. Use estados salvos (`--snap T`, num ciclo exato).
- **Capture na troca de página.** No instante da troca, a página nova está completa. `run-regs -F DE:ARQ` grava
  cada uma; do lado do Apple, o py65 a partir de cada estado (`sfaflips.py`), que é idêntico ao AppleWin fora
  das cargas.
- **Compare pixels, não bytes**, e conte só os que ficam a mais de 2 pixels de uma borda de cor
  (`sfpixflips.py`): o porte pinta franjas diferentes da regra de conversão, e isso não é defeito.
- **Algo que existe só no instante da troca não se vê:** o jogo pode apagar uma forma 1 ms depois da troca, nos
  dois computadores. Confira a ordem (desenho, troca, apagamento) antes de chamar de defeito.

**Figuras feitas para o pontilhado do Apple.** A explosão do Sky Fox é desenhada com `ORA` e tem o miolo
listrado (`55 2A`). No Apple, os pontos do chão verde completam o branco; no TK2000, com o chão trocado, sobram
furos verdes. Procure figuras com `ORA`/`EOR` e listras no meio, e olhe o resultado sobre o céu e sobre o chão.
Para pôr vermelho e branco (como o FIREBALL do River Raid), `ORA` não serve: o vermelho (ponto da direita + bit 7)
somado ao chão vira branco, e o bit 7 tinge o resto do byte. O que funcionou:
- **Uma rotina por byte:** 0 não mexe; um byte com o bit 7 substitui o fundo; um byte só branco faz `ORA` e
  apaga o bit 7. Num byte vermelho que tocaria o contorno, o vermelho vira branco (senão o fundo fica preto).
- **A coluna da figura em par**, para os pares de pontos do desenho caírem nos do TK2000; o apagamento tem de
  usar a mesma coluna.
- **Sem mudar a rotina genérica de figuras:** desvie a chamada (`jsr XB`) e, só para as figuras da explosão
  (pelo endereço dos dados), troque o op automodificado por `jsr EXPL / nop`; depois devolva os bytes.
- **Os dados novos**, com o mesmo tamanho em bytes, entram como "figura recolorida" e ficam fora da troca de
  cores, que senão mexeria neles.
- **Lugar livre:** a página da pilha abaixo do ponto mais fundo medido (ali, `$0185-$01D0`; a pilha não passou
  de `$01EE`).

### 9.6e Vencer a missão sem jogar até o fim (Sky Fox, nov/2026)

O caminho da vitória quase nunca aparece nas medições. Para testá-lo:
- **Ache a condição** a partir do texto ("You Won!" no disco) e do código em volta: no Sky Fox, contadores de
  tanques, aviões e naves-mãe a zero chamam a próxima onda; sem onda, a vitória.
- **Zere os contadores** num estado da base: no lockstep com `-p ADDR=VAL` (os dois lados) e no emulador do
  TK2000 com `run-regs -w T:ADDR:00` (no endereço do porte, depois da troca de páginas).
- **Cuidado com código que o jogo copia para a RAM** (ali, um trecho por cenário em `$67AE`): num estado salvo
  depois da cópia, a memória do Apple tem a versão do Apple, e o porte montado a partir dela também. Isso parece
  um defeito de relocação, mas o jogo copia a versão relocada. O `sflockstep` agora põe ali o modelo do porte
  quando o reconhece.
- **Telas de fim de jogo** costumam ser um laço próprio: um ajuste de tela feito no laço da base (preto e
  branco, teclas) não chega lá.

### 9.6f Um longplay, e código guardado em duas cópias (Sky Fox, nov/2026)

- **Gravar um longplay acha defeitos.** Um roteiro de teclas de 3,5 min (dois jogos com um CTRL+R no meio) achou
  um defeito que nenhum lockstep tinha visto. Nenhum teste curto jogava dois jogos seguidos, ouvindo o som.
- **Monte o roteiro com retorno.** Use uma captura por segundo e os contadores do jogo (tanques, aviões, vidas)
  despejados a cada segundo. Assim dá para saber se um tiro abateu, sem adivinhar pela imagem. O emulador é
  determinístico: as mesmas teclas dão o mesmo jogo, mas uma mudança no código (ciclos) muda as horas dos
  abates. Para acertar sem mirar: mísseis teleguiados (H + FIRE em sequência) e cenários de treino com o
  inimigo logo à frente.
- **Menus que leem o joystick só em certos quadros** pulam um ou dois itens com o mesmo toque. Ache um toque
  que dê certo (ali, 0,8 s a cada 2 s) e confira pela captura.
- **O som do emulador não tem exatamente 44.100 amostras por segundo emulado** (ali, ~3,5% a mais). Estique o
  áudio (`asetrate=N/T,aresample=44100`) para o som não se atrasar ao longo do vídeo.
- **Código com duas cópias.** Uma troca de instrução feita no código carregado (o gancho do som no buraco
  `$45F8` da página 2) não chega à reserva de onde o jogo restaura esse código depois. No Sky Fox, os buracos da
  página 2 são restaurados no Restart a partir de uma tabela do t32. Ao trocar código num buraco da tela, numa
  área que o jogo redesenha ou num modelo copiado, procure os mesmos bytes no resto do disco
  (`find(b'\x4c\xa5\x6b')`) e troque todas as cópias.

### 9.7 Sons: a Mockingboard no alto-falante (Sky Fox, nov/2026)

- **Meça os dois originais**: com e sem a placa o jogo pode soar completamente diferente (o Sky Fox sem placa
  chia no voo; com a placa o voo é quase mudo, e a música do título e a turbina só existem nela). Para ouvir a
  placa: emule-a no py65 (`sfmb.py`; a detecção lê o contador do temporizador 1 duas vezes e espera que ele
  tenha descido, então ele tem de correr mesmo sem ninguém tê-lo ligado) e toque o registro dos AY (`ay.py`);
  confira com o WAV do AppleWin (`awrun.py --mb`; no sa2 sem áudio o driver `dummy` do SDL só abre um
  dispositivo: desligue o alto-falante e grave antes de esperar a trava do áudio, `applewin-key.patch`).
- **Uma voz de 6**: tire a nota mais aguda tocando a cada momento; a melodia de uma voz só costuma trocar de
  voz no meio da música (pegar uma voz fixa caiu no baixo aos 14 s). Onde a música vira acompanhamento rápido
  a voz mais alta fica feia: ofereça só um trecho (o tema) repetindo.
- **O processador é o som**: o TK2000 só soa enquanto o código liga e desliga o cone. Ache onde o jogo espera
  (um laço de leitura do FIRE chamado ~4.850 vezes por segundo deu a turbina: uma amostra por chamada, volume
  pela largura do pulso, ruído por LFSR) e meça o custo: as esperas ficaram ~4,4 vezes mais lentas e as
  contagens delas foram divididas para o texto piscar no tempo do Apple; o lockstep atravessa a espera inteira
  até uma das saídas (trechos com várias saídas).
- **Sem espera nenhuma** (a abertura desenhava sem folga): toque uma fatia de cada quadro e adiante o relógio
  da música pelo tempo do desenho medido; a música sai picotada mas no andamento, e a animação fica mais lenta.
  Mostre prévias de fatias diferentes (1/3, 1/2, 2/3) com o número de quadros por segundo de cada uma. Uma
  abertura que conta quadros fica mais longa: toque a música poucas vezes e depois devolva o processador.
- **O TK2000 não tem relógio**: contar chamadas do motor de som como tempo falha quando o ritmo delas varia
  (de ~30 a ~350 por segundo no voo do Sky Fox): a regra "30 ms sem clique" virou 27 estalos em vez de 55.
  Simule a regra implementada sobre os cliques do original e deixe o dono do projeto ouvir antes de fechar.
- **Teclado sem latch**: uma camada que só varre a matriz a cada N leituras perde toques rápidos quando o jogo
  passa a ler menos vezes por segundo (a música dobrou o quadro): force a varredura onde o código novo gasta o
  tempo.
- **Um laço de espera é som de graça**: a corrida no tubo do Sky Fox esperava ~93% de cada quadro num laço
  `dey/dex` que encurta (a nave acelera); trocado por um som que faz o mesmo (o contador, o carry de saída) e gasta
  o mesmo tempo, a corrida não muda de ritmo. Conte os ciclos dos dois no py65 para cada valor do contador (o
  chiado custa mais quando o cone troca: calibre a média ponderada pelo tempo) e confira a duração no emulador.
- **O som some quando o processador vai fazer outra coisa**: na placa o AY continua tocando sozinho durante uma
  carga de disco ou um desenho longo; no TK2000 vira silêncio. Meça o que o original faz em cada buraco (no Sky Fox:
  a carga do pacote do tubo e o desenho da imagem entre a turbina e o zuuum; o fim da corrida sem espera) e ofereça
  o que custa tempo. Quando a espera some, o laço pode passar a chamá-la muito mais vezes (a cada ~10 ms): uma
  "cauda" que diminui por chamada, não por quadro.
- **Antes de trocar uma rotina, procure quem a reescreve**: a espera da corrida do Sky Fox vira, por código que se
  altera, a da volta ao tubo no pouso (`inc` no lugar de `dec`, outro alvo no `cmp`), um caminho que nenhuma medição
  rodou; a troca tem de cobrir as duas formas (ou devolver a original na que não interessa).
- **"Livre" pelas medições de uso não basta**: elas não contam as cargas de disco, e o código em volta delas também
  usa memória (o Sky Fox guarda a página zero em `$1F29-$1F3F` antes de cada carga). Procure no fonte todas as
  referências ao trecho (`L1Fxx`, `$1Fxx,x`) e ponha um `.assert` no limite; o sintoma foi um travamento minutos
  depois, na primeira carga.
- **Som numa rotina compartilhada** (o decodificador de imagens, usado em todas as telas): ganchos que só tocam com
  uma marca ligada pela chamada que interessa, e a altura do tom recalculada para o ritmo daquele laço (amostras por
  segundo = bytes desenhados / tempo medido). Mudar a rotina de som muda também as esperas que já estavam afinadas:
  meça de novo o tom (em vários trechos: um só pode enganar) e o pisca.
- **Medir o tom**: o pico do espectro de um som de 1 bit com ruído engana (harmônicos); confira em vários trechos e
  com a conta (incremento / 256 x amostras por segundo).
- **Espaço**: o código que só roda com a placa (o tratador de interrupção, o caminho "placa achada") nunca roda
  no TK2000 e é o lugar natural do som novo; zeros no fim de um pacote também servem, conferindo que nada
  escreve ali; num pacote que muda de endereço no TK2000, monte no endereço do TK2000 (a troca de código entra
  depois da realocação) e divida o código entre dois lugares se não couber.
- **Efeitos que o original espalha entre os quadros** (o Sky Fox sem placa: o tiro e a explosão são rajadas de
  cliques, um por tique do motor de som) não se ouvem quando o porte junta cada rajada num estalo. Faça como no
  riverraid-tk2000: uma rajada contínua e curta na hora do evento, com o jogo parado esse tempo (o tiro: ~25 ms;
  a explosão: ~0,2 s). Picotar o som entre os tiques não serve: eles chegam em rajadas (0,1 ms a 20 ms).
- **Um som do original pode servir a vários eventos.** Registre quem chama (`run-regs -L ADDR:ARQ` dá o endereço
  de volta na pilha) e case com os contadores do jogo. No Sky Fox, o som A era a explosão de avião e de tanque
  (por caminhos diferentes) e também um som periódico do voo, que ficou com o estalinho.
- **Memória para código novo:** despeje a RAM inteira em várias fases (`run-regs -m 0000:65536`) e procure zeros
  que ficam zeros em todas, dentro de pacotes carregados quando o código roda. Código que só existe numa fase (no
  Sky Fox, o t29 só está em `$F000` no voo) precisa de uma porta sempre carregada que confira uma marca antes de
  chamá-lo. E respeite o "som desligado" do jogo (ali, o CTRL+S troca um opcode).
- **Conferir o som pelo tempo do WAV engana:** o emulador não dá exatamente as mesmas amostras por segundo o
  tempo todo (escorregou 1,7 s em 100 s). Confira pelos cliques: registre o PC do `bit $C030` da rotina com `-L`
  e conte cliques e duração por evento.

## 16. Lições do porte do Kung Fu Master (`kungfu-tk2000`, nov/2026)

O primeiro porte de Apple II (§9): um disco DOS 3.3 crackeado, o código original rodando sem
mudanças.

- **Prefira uma cópia crackeada**: seus arquivos são binários DOS 3.3 simples e seu carregador
  é simples; senão a proteção contra cópia seria o primeiro problema.
- **O lockstep só prova o que percorreu**: dois bugs chegaram ao dono do projeto em caminhos
  que ele nunca tomou (os textos das opções do menu: tabelas de ponteiros só em parte
  realocadas; setas mortas durante o jogo). Depois do lockstep, passe por cada opção de menu e
  cada tecla no emulador de verdade.
- **Calibração pulada**: a tela de calibração do joystick do jogo, pulada com uma tecla,
  deixava os limites dos paddles em 0, e assim nenhuma direção era registrada; pré-defina-os na
  imagem (centro 45; limites 22, 45, 86, `$FF`). Confira os controles pela **memória** (os bits
  de direção do jogo), não por capturas de tela: um andar que rola faz o jogador parecer parado.
- **Também não confie numa captura de tela para o som**: a "música da demonstração" que o dono
  do projeto ouviu era o bipe da ROM. O original do Apple não tem efeito sonoro nenhum, só duas
  músicas (o tocador em L875C).
- **Alterando código**: um disassembler que gera `.byte` para dados ainda precisa gerar os
  bytes de opcode alterados quando uma alteração cai numa instrução com imediato (bug do
  `disa2.py`, corrigido).
- **Espaço**: a camada do TK no antigo lugar do carregador (`$5B00-$5DFF`) encheu rápido; o
  código extra (efeitos sonoros, música) foi para a RAM sob a ROM depois dos dados compactados
  (`SFX_AT`, passado ao montador pelo build), alcançado pela tabela de saltos.
- **Ganchos para melhorias** (`relocs.improvements`): troque uma instrução de 3 bytes num
  evento conhecido do jogo por um `JSR` para a tabela de saltos; a rotina faz o seu trabalho
  extra e depois a instrução trocada (ou `JMP` para o destino do `JSR` trocado). Eventos usados:
  um golpe acerta (ruído de acerto, ~5 ms), o jogador é atingido (baque), o jogador morre (tom
  descendente, o jogo está parado de qualquer jeito), um chefe é derrotado (fanfarra), o tempo
  acaba, o fim do andar (a callback que a contagem de pontos chama, `$851F` -> próximo andar), o
  topo do laço principal (a cada quadro).
- **Efeitos sonoros que o original não tem**: rajadas curtas (5-6 ms) durante o jogo não são
  percebidas como atraso; sons mais longos só onde o jogo para de qualquer jeito (morte, chefe
  derrotado). O dono do projeto gostou de todos. Prévias: WAVs renderizados a partir dos
  cliques do alto-falante registrados.
- **Música a partir de um MIDI** (`tools/midi2tk.py`): uma melodia de semicolcheias -> passos
  (número da nota ou pausa), por nota um atraso e uma contagem de meios períodos para um laço de
  7 ciclos, transposta uma oitava acima (tons de bipe soam melhor mais agudos). Tocada na
  primeira tela da demonstração até o SPACE, e a cada novo andar até uma tecla de movimento; o
  jogo espera enquanto isso. O dono do projeto escolheu 10% mais rápido que o andamento do MIDI
  (passos de 136 ms).
- **Teclas do menu**: as setas do TK2000 servem também de teclas do menu enquanto o overlay do
  menu está carregado (DOWN = RETURN = próxima opção, LEFT/RIGHT = SPACE = mudar); RETURN
  sozinho mantém o último nível. O modo KEYBOARD foi feito para se comportar como o JOYSTICK
  (os dois são as setas no TK2000). Dois jogadores mantidos (eles se revezam; um joystick
  basta).
- **Nunca morrer** (CTRL-N, ideia do dono do projeto, para explorar todos os andares): pula a
  perda de energia e a morte por fim de tempo; um bipe de duas notas, subindo/descendo,
  confirma; a linha de ajuda do menu, liberada ao remover o CTRL-S (som sempre ligado: "as
  pessoas querem nostalgia"), mostra isso. Texto nos próprios códigos de caractere do jogo
  (dígitos 0-9, letras a partir de 10).
- **Distribuição**: `dist/kungfu.ct2` e `dist/kungfu.dsk` no repositório do projeto (privado);
  um `.wav` da fita para o hardware real fica só local (escolha do dono do projeto).
  `INSTRUCTIONS.txt` explica a carga, as teclas e os golpes.
- **A tela de calibração do joystick removida** (nov/2026): inútil no TK2000 (valores fixos dos
  paddles a partir das setas, limites pré-definidos na imagem), então a entrada do G salta
  direto para a demonstração; o espaço dela no overlay guarda a carta do arcade (Silvia
  sequestrada) desenhada com a própria fonte do jogo (duas marcas que faltavam emprestadas a
  códigos de fonte não usados durante o desenho), mostrada depois do menu de opções cada vez que
  um jogo começa (gancho no `LDA #'G' / JSR load` do menu). Mantenha a tela do menu em mono
  enquanto o overlay carrega, senão ela pisca franjas de cor.
- Em aberto: um lampejo embaralhado na página 2 enquanto o painel de placar recarrega depois de
  uma vida perdida; a imagem dos créditos (O) não cabe sob a ROM; uma versão em disco baseada
  no TKDOS (não agora).
