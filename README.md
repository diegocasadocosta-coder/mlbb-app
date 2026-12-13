# Agente local de captura MLBB

Roda no PC do treino, ao lado do Mobile Legends emulado / OBS, e coleta dados
da tela de forma independente, sem tocar no jogo. Regiões já calibradas a
partir do vídeo de exemplo do Diego (POV do jogador, overlay do OBS com
barras pretas em cima/embaixo): placar no topo central, minimapa no canto
superior esquerdo, anúncios no centro e KDA do jogador no topo direito.

## Instalação no Windows (uma vez só, dois cliques)
1. Instale o **Python 3** de python.org marcando **"Add python.exe to PATH"**
   na primeira tela.
2. Instale o **Tesseract OCR** (github.com/UB-Mannheim/tesseract/wiki) com as
   opções padrão. Ele é quem lê os números do placar.
3. Descompacte esta pasta, por exemplo em `C:\MLBB-Agente`.
4. Dentro da pasta, clique duas vezes em **`1-INSTALAR.bat`** e espere
   terminar. Se o Windows mostrar um aviso azul (SmartScreen), clique em
   "Mais informações" e depois "Executar assim mesmo" — é só um script de
   instalação local.

## Uso em cada treino
1. Abra o emulador e o OBS do jeito que vocês já gravam.
2. Clique duas vezes em **`2-INICIAR-CAPTURA.bat`** (pode minimizar a
   janelinha preta). Se aparecer "AVISO: Tesseract OCR não encontrado",
   instale o Tesseract antes de jogar — sem ele nada é lido.
3. Jogue o treino normalmente. O agente lê placar/relógio a cada 2 segundos,
   detecta anúncios (first blood, Turtle, Lord, torre, double/triple kill,
   maniac, savage) marcando-os para conferência, e salva recortes do
   minimapa/anúncios/KDA.
4. Ao terminar, volte à janelinha e aperte **Ctrl+C**. Ele salva
   `captures\events.json`.
5. No painel "MLBB Análise de Treinos", importe o `events.json`.

## Se algo não funcionar
- **"Python nao encontrado"**: reinstale o Python marcando
  "Add python.exe to PATH" e rode o `1-INSTALAR.bat` de novo.
- **events.json vazio / nenhum número na janela**: confira se o jogo está
  em tela cheia no monitor principal e se o Tesseract está instalado;
  mande um recorte `captures\*-scoreboard.png` para recalibrar.
- **Jogo em outro monitor**: troque `"monitor"` no `config.json` (1 =
  principal).
- **Resolução ou overlay mudou**: ajuste as regiões em `config.json`
  (frações da tela, de 0 a 1).

## O que ele coleta hoje / próximos passos
Hoje: placar e relógio por OCR (com filtro que rejeita leitura absurda e
detecta nova partida), eventos de anúncio com nível de confiança e marcação
de "conferir", e recortes periódicos para calibração. Próximos passos com
mais gravações de treino: confirmar anúncios pelo placar (contador
automático de Turtle 1/2/3), ler draft e tela final automaticamente, e
rastrear os ícones do minimapa para o mapa de calor automático.
