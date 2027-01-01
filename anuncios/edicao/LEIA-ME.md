# Edição dos vídeos

O arquivo montar.py controla os cortes, destaques, ilustrações e legendas. voz.py contém os roteiros. As narrações em português brasileiro usam a voz sintética Francisca via edge-tts. Cada MP3 tem um JSON com os tempos das palavras. Não é preciso gerar a voz de novo para ajustar a edição.

No Linux, com FFmpeg, Cairo, Noto Sans Black e Bold nas pastas indicadas em montar.py, instale pillow, numpy, opencv-python-headless, cairosvg e edge-tts em um ambiente virtual. Execute os comandos nesta pasta. A exportação substitui os MP4 na pasta superior.

- Para conferir os quadros, use `python montar.py proof 0 1 6 13 16`.
- Para exportar, use `python montar.py export 0 1 6 13 16`.
- Para mudar a fala de um produto, ajuste as frases em voz.py e os índices dos cortes em montar.py. Para refazer apenas a voz da impressora, use `python -c 'from voz import *; asyncio.run(run(0,scripts[0]))'`. O texto vai para o serviço de síntese de voz.

A numeração interna segue a posição na vitrine quando os produtos foram coletados. 0 corresponde à impressora, 1 ao temporizador, 6 ao espremedor, 13 ao debulhador e 16 à extratora.

Referências do Neuropad na seção IA · Inteligência artificial

- Vídeo, desenho e animação com IA
- AI Prompt - Cheat Sheet for video creation
- 20 projetos para montar um estúdio de vídeo com IA

As peças usam cortes por frase, animações calculadas por quadro, pausas de leitura, revisão por grade e finalização em FFmpeg.
