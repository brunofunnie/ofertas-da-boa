# Ofertas da Boa

Vitrine WordPress com MySQL 8.4. O Docker Compose mantém dois volumes, um para os arquivos do WordPress e outro para o banco. O tema em `tema/` e o plugin em `plugin/` são montados diretamente no serviço.

## Instalação local

1. Crie um arquivo `.env` com `MYSQL_PASSWORD` aleatório. O endereço padrão é 127.0.0.1. Para a rede local, defina também `LAN_IP` com o IPv4 da máquina.
2. Execute `docker compose up -d` e conclua a instalação em `http://IP:8321/` pelo endereço que será usado para acessar o site. Selecione Português do Brasil.
3. Em Aparência → Temas, ative Ofertas da Boa. Em Plugins, ative Ofertas da Boa • Links pendentes. Remova o post padrão do WordPress.
4. Para importar os oito exemplos com fotos do Unsplash e links de busca, execute `docker compose run --rm -T cli wp eval-file - < exemplos.php`.

## Catálogo

A vitrine é uma lista de cartões com foto, nome e um botão para a loja. Não há página de detalhes: o endereço de um produto leva à página inicial. Em Produtos → Adicionar produto, preencha o título, a categoria e a foto de capa. Na barra lateral do Gutenberg, em Produto → Detalhes da vitrine, informe a loja e o link de afiliado e, se quiser, escolha Mais fotos. Com duas ou mais fotos, o cartão vira um carrossel, que gira com o mouse em cima e tem setas. O botão mostra a logo do Mercado Livre, da Shopee ou do AliExpress conforme o domínio do link. Outras lojas aparecem pelo nome. Use tags de produto para as seleções como “Para presentear”. As categorias com produtos aparecem no menu, com foto automática. Use Rascunho para preparar uma oferta antes de publicar. Ao rolar a página, os próximos produtos carregam sozinhos, de 24 em 24.

Cada produto tem um código curto e fixo, mostrado na coluna Código de Todos os produtos e de Links pendentes. Por padrão é o número sequencial com cinco dígitos (00001); dá para trocar por uma palavra curta, toda junta, como laranja12. O contador não reaproveita números, e o código não pode repetir o de outro produto. A busca do site e do painel aceita várias palavras, procura pelo código e tolera pequenos erros de digitação.

Para parar, use `docker compose stop`. Para iniciar novamente, use `docker compose up -d`. O conteúdo cadastrado fica nos volumes locais e precisa de backup separado do tema.

## Editor do site

Em Aparência → Editor, abra Modelos para editar a página inicial, a página de produto (post individual), os arquivos de categoria e a busca. O catálogo mostra seis produtos por vez, ordenados por data ou nome. As seleções vêm das tags com produtos publicados. A parte “Grade e cartões de produtos” controla os cartões usados na página inicial, nas categorias e na busca. As partes de modelo também incluem o cabeçalho e o rodapé.

O bloco Cartão do produto monta as fotos, o nome e os botões das lojas. As alterações salvas no Editor do site ficam no banco do WordPress e têm prioridade sobre os arquivos do tema.

## Publicação

O domínio ofertasdaboa.com.br e o www usam o destino HTTP ofertas-vitrine-gateway na porta 80 da rede compartilhada. O www redireciona para o domínio principal. A administração fica em https://painel.ofertasdaboa.com.br/wp-admin/ atrás do Cloudflare Access. Mantenha os links permanentes no formato simples para as rotas públicas do gateway. No domínio público apenas a raiz e os recursos estáticos permitidos são servidos. Ao alterar gateway.conf, valide e recarregue o nginx do gateway.

Os exemplos são identificados pelo nome de loja “Mercado Livre (busca de exemplo)” e levam a buscas sem comissão. Antes do lançamento comercial, substitua os exemplos por produtos revisados e reveja a visibilidade nos mecanismos de pesquisa em Configurações → Leitura.

A stack ofertas-vitrine pertence ao Dockhand do ambiente bart. O manifesto no volume do Dockhand é o `vps/compose.yaml` com os caminhos absolutos de /opt/ofertas-vitrine, onde ficam o tema, o plugin, o coletor e gateway.conf.

## E-mails do WordPress

Para enviar pelo Resend, defina `RESEND_API_KEY` e `RESEND_FROM_EMAIL` no `.env` do Compose. Use um remetente de um domínio verificado no Resend. Em produção, monte `/opt/ofertas-vitrine/plugin/mu-plugins/ofertas-resend.php` no caminho indicado pelo manifesto da stack. Recrie o contêiner do WordPress após alterar a configuração. Com a chave e o remetente configurados, o WordPress usa o SMTP do Resend na porta 465 com TLS.

## Links pendentes

O plugin `plugin/ofertas-curadoria/` adiciona Produtos → Links pendentes ao painel. A tela usa a mesma tabela de Todos os produtos, com uma aba para cada situação. Os ícones mostram o nome da ação ao passar o mouse. Publicar, trocar link, marcar como pausado e mover para a lixeira pedem confirmação, também em Todos os produtos e no botão Remover do site. Um produto pendente é um rascunho do WordPress com o anúncio da loja e ainda sem o seu link.

1. Cada lista mostra 25 produtos por página, o limite aceito pelo gerador do Mercado Livre. Use Copiar endereços para copiar os da página aberta.
2. Gere os links na sua conta. Para o Mercado Livre, use o [gerador oficial](https://www.mercadolivre.com.br/afiliados/linkbuilder#hub) com a etiqueta ofertasdaboa.
3. Cole no primeiro campo da lista. Cada link vai para uma linha. Use Conferir links.
4. O coletor abre cada link e confere se ele leva ao anúncio daquela linha. No Mercado Livre, confere também a etiqueta e traz a foto principal. Nas outras lojas, a foto precisa ser adicionada, e a titularidade do link precisa ser conferida por você.
5. Os aceitos aparecem em Prontos para publicar. Só produtos com foto podem ser publicados.

O aviso “Este produto não cumpre com os requisitos do Programa”, colado no lugar do link, ou o botão Anúncio pausado descartam aquele anúncio. Se houver outra loja para o mesmo produto, ela assume o lugar. Sem alternativa, o produto vai para Sem anúncio disponível, onde é possível informar outro endereço. Excluir manda para a lixeira, e o mesmo item do catálogo não volta a ser coletado.

## Selos de preço

Em Produtos → Selos de preço, defina faixas de preço com nome, cor e ícone. O valor de cima não entra na faixa: um produto de R$ 100,00 fica na faixa seguinte. O site público não mostra o preço, apenas o selo no cartão. As faixas viram filtros no cabeçalho da vitrine pelo endereço `?selo=slug-da-faixa`, que se combina com categoria e busca.

O coletor lê o preço dos links do Mercado Livre e atualiza a cada 12 horas os produtos publicados, seis por rodada. Cada produto guarda o valor em `_odb_preco_centavos` para o filtro e os detalhes em `_odb_preco`. Produtos sem preço coletado não mostram selo e ficam fora dos filtros de preço.

## Coletor

O serviço `coleta` executa `vps/coleta.py`. A cada dez segundos ele pergunta ao WordPress, pela rede interna, se há links para conferir. A cada 30 minutos lê o catálogo do Barone e cria até cinco pendentes. O redirecionador `/go/` só identifica o anúncio, e o link de afiliado do criador é descartado. O coletor não publica nada.

As credenciais ficam em /opt/ofertas-vitrine/coleta.env: COLETA_TOKEN, EVERYTHING_HELPER_MCP_URL e EVERYTHING_HELPER_MCP_TOKEN. O WordPress guarda só o SHA-256 do COLETA_TOKEN, na opção odb_coleta_hash. A leitura de anúncios do Mercado Livre usa o everything-helper. A função `converter` em `vps/ofertas.py` está preparada para gerar links da Shopee e do AliExpress, mas só será ligada quando houver credenciais oficiais.

Testes do coletor com `python3 -B -m unittest discover -s vps`.

## API do Mercado Livre (aguardando aprovação)

A aplicação Ofertas da Boa Vitrine está em revisão no DevCenter. O serviço `mercadolivre` atende os dois endereços cadastrados e fica desligado até a aprovação:

- `https://ofertasdaboa.com.br/webhook/mercadolivre/callback` recebe a autorização OAuth. Só aceita um pedido iniciado pelo comando `conectar`, com state e PKCE, válido por dez minutos e uma vez.
- `https://ofertasdaboa.com.br/webhook/mercadolivre/notificacoes` recebe o POST dos tópicos items, items_prices e public_offers, registra no log e responde 200. A notificação não é assinada e não altera nada no site. O alcance em anúncios de terceiros não foi confirmado.

Depois da aprovação, preencha ML_APP_ID, ML_SECRET e ML_ATIVO=sim em /opt/ofertas-vitrine/mercadolivre.env. Então execute `docker exec ofertas-vitrine-mercadolivre-1 python -B /app/mercadolivre.py conectar` e abra o endereço mostrado com a conta principal do Mercado Livre. O token fica em /opt/ofertas-vitrine/mercadolivre-dados e é renovado quando usado. Para ver se a API libera as fotos de um anúncio, use `testar MLB123` no lugar de `conectar`. A coleta da galeria ainda não existe.

## Remover um produto

Entre em https://painel.ofertasdaboa.com.br com uma conta que possa excluir produtos. Cada cartão mostra o botão Remover, que envia o produto para a lixeira do WordPress na hora e oferece Desfazer. O domínio público descarta cookies e nunca mostra o botão.

Para vídeo local autorizado, `python3 vps/quadros.py video.mp4 pasta-nova` gera até cinco quadros dos primeiros dois minutos. Requer ffmpeg e ffprobe.

## Fotos no cartão

Com o mouse sobre o cartão, as fotos giram sozinhas. Ao clicar na foto, ela abre ampliada, com as miniaturas do produto empilhadas ao lado, o nome e os botões das lojas. A capa e as fotos de Mais fotos entram na lista. O acesso à loja fica no nome e nos botões. A página do link curto mostra só a foto principal do anúncio. A segunda imagem dessa página pertence a uma recomendação e não deve ser usada.
