---
name: ofertas-da-boa
description: Produzir ou revisar anúncios verticais de produtos do Ofertas da Boa no padrão aprovado da versão 8, com demonstração real, voz de Maria Júlia, assinatura, trilha e código de busca. Use também para escolher músicas e preparar prévias desses anúncios.
---

# Anúncios do Ofertas da Boa

## Preparar o material

- Confira o produto, a variante e o código atual em `_odb_codigo`. Preserve os zeros e teste a busca pública. Confirme a correspondência com a oferta antes de exportar.
- Pesquise as filmagens do zero para cada produto. Não há loja, plataforma ou URL de origem predeterminada. Priorize material próprio ou autorizado para publicidade. Guarde os links reais, modelo, trechos usados e situação das permissões em `fontes.md` **na pasta daquela edição**. Sinalize incertezas, inclusive antes de veicular. Não apresente uma demonstração de terceiros como teste próprio.
- Escolha a ação antes de escrever. Comece pelo resultado mais interessante nos primeiros dois segundos. Mostre o uso e o resultado em 6 a 10 tomadas distintas, com pelo menos 80% de vídeo real. Não reutilize trecho, mesmo recortado. Se faltar a ação principal, informe a lacuna. Evite substituir a demonstração por fotos.
- Escreva uma fala curta e coloquial ligada ao que se vê. Gere só a demonstração e a chamada para a bio com Maria Júlia, ID `YjdHE4OrNCB1UaloTyxb`, ElevenLabs `eleven_v4`, direção `[friendly]`. Deixe uma pausa antes da chamada. A montagem já insere as duas frases de marca uma vez, usando a gravação aprovada de 8,775 s. Não as gere de novo.
- Mantenha o produto em movimento durante a assinatura. Use o código compacto no alto à direita e o botão menor no final. Inclua o código também em `postagens.md`. Não publique automaticamente.

## Montagem reproduzível

Use uma pasta própria para cada edição. O programa substitui `previa.jpg`, `anuncio.mp4` e `mix.mp3` nessa pasta. A receita inclui as fontes Noto Sans e os arquivos de mídia usados na montagem. Instale Python 3.12, Cairo e FFmpeg com FFprobe e libx264. Prepare o ambiente a partir da pasta da skill. O ambiente virtual pode ser recriado e não precisa ser versionado.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

Copie [o exemplo da impressora](examples/impressora.json) ou [o da extratora](examples/extratora.json) para `anuncio.json`. Refaça os valores para o produto. Cada exemplo usa a duração final, já com a assinatura.

- `video.mp4` contém as tomadas de origem. Para várias fontes, organize antes uma sequência sem música, com taxa de quadros constante e espaço de cor uniforme. O editor usa somente a imagem.
- `voz.mp3` é a locução limpa. `palavras.json` é a lista de palavras do ElevenLabs com `text`, `start` e `end` em segundos, sem tags de direção. Confira os tempos. Em `legendas`, informe os índices iniciais dos grupos antes da chamada, contando do zero.
- `assinatura` marca o segundo de silêncio na voz antes da chamada. A primeira palavra posterior começa a chamada. `duracao` deve acomodar a voz inteira mais 8,775 s e uma pequena folga, totalizando 18 a 25 s.
- Cada linha de `tomadas` usa a ordem `[início no anúncio, entrada no original, saída no original, centro X, centro Y, zoom]`. Tempos em segundos, centros de 0 a 1 e zoom a partir de 1. Comece em zero. Confira os recortes no celular.
- `efeito.wav` contém um efeito discreto da ação. `efeito` indica o início em segundos. Se houver vários efeitos, monte-os num único WAV sincronizado e use início zero.
- Escolha `trilha` como texto de `01` a `10`, variando as escolhas recentes conforme a ação. Consulte os nomes em `assets/trilhas/`. Use `00` para a trilha original da versão 8. A montagem ajusta música a −31 LUFS e voz a −16 LUFS. Não use uma prévia com voz como trilha.

Execute na pasta da skill com o caminho da edição.

```sh
.venv/bin/python scripts/montar.py PASTA_DA_EDICAO --previa
.venv/bin/python scripts/montar.py PASTA_DA_EDICAO
```

A prévia mostra uma imagem de cada tomada. Revise a reprodução final em movimento, sincronização de legendas, marca, código, transições e picos. O script verifica intervalos sobrepostos e decodificação do arquivo. Ele não detecta imagens duplicadas em arquivos distintos nem confirma permissões comerciais. Entregue os vídeos, os textos, as fontes e as ressalvas relevantes.
