# Ofertas da Boa

Vitrine WordPress com MySQL 8.4. O Docker Compose mantém dois volumes, um para os arquivos do WordPress e outro para o banco. O tema em `tema/` é montado diretamente no serviço.

## Instalação local

1. Crie um arquivo `.env` com `MYSQL_PASSWORD` aleatório. O endereço padrão é 127.0.0.1. Para a rede local, defina também `LAN_IP` com o IPv4 da máquina.
2. Execute `docker compose up -d` e conclua a instalação em `http://IP:8321/` pelo endereço que será usado para acessar o site. Selecione Português do Brasil.
3. Em Aparência → Temas, ative Ofertas da Boa. Remova o post padrão do WordPress.
4. Para importar os oito exemplos com fotos do Unsplash e links de busca, execute `docker compose run --rm -T cli wp eval-file - < exemplos.php`.

## Catálogo

A vitrine é uma lista de cartões com foto, nome e um botão para a loja. Não há página de detalhes: o endereço de um produto leva à página inicial. Em Produtos → Adicionar produto, preencha o título, a categoria e a foto de capa. Na barra lateral do Gutenberg, em Produto → Detalhes da vitrine, informe a loja e o link de afiliado e, se quiser, escolha Mais fotos. Com duas ou mais fotos, o cartão vira um carrossel, que gira com o mouse em cima e tem setas. O botão mostra a logo do Mercado Livre, da Shopee ou do AliExpress conforme o domínio do link. Outras lojas aparecem pelo nome. Use tags de produto para as seleções como “Para presentear”. As categorias com produtos aparecem no menu, com foto automática. Use Rascunho para preparar uma oferta antes de publicar.

Para parar, use `docker compose stop`. Para iniciar novamente, use `docker compose up -d`. O conteúdo cadastrado fica nos volumes locais e precisa de backup separado do tema.

## Editor do site

Em Aparência → Editor, abra Modelos para editar a página inicial, a página de produto (post individual), os arquivos de categoria e a busca. O catálogo mostra seis produtos por vez, ordenados por data ou nome. As seleções vêm das tags com produtos publicados. A parte “Grade e cartões de produtos” controla os cartões usados na página inicial, nas categorias e na busca. As partes de modelo também incluem o cabeçalho e o rodapé.

O bloco Cartão do produto monta as fotos, o nome e os botões das lojas. As alterações salvas no Editor do site ficam no banco do WordPress e têm prioridade sobre os arquivos do tema.

## Publicação

O domínio ofertasdaboa.com.br e o www usam o destino HTTP ofertas-vitrine-gateway na porta 80 da rede compartilhada. O www redireciona para o domínio principal. A administração fica em https://vitrine.ofertasdaboa.com.br/wp-admin/ atrás do Cloudflare Access. Mantenha os links permanentes no formato simples para as rotas públicas do gateway. No domínio público apenas a raiz e os recursos estáticos permitidos são servidos. Ao alterar gateway.conf, valide e recarregue o nginx do gateway.

Os exemplos são identificados pelo nome de loja “Mercado Livre (busca de exemplo)” e levam a buscas sem comissão. Antes do lançamento comercial, substitua os exemplos por produtos revisados e reveja a visibilidade nos mecanismos de pesquisa em Configurações → Leitura.

## Curadoria na VPS

Na tabela Produtos do Baserow, preencha Produto, Loja e Link de afiliado próprio (HTTPS). Se houver uma referência, preencha também Criador e Referência original. A descrição inicial, as características e a categoria seguem para o WordPress. O operador confere a titularidade do link antes de marcar Aprovado.

O fluxo Curadoria → Rascunhos no n8n consulta até 20 linhas aprovadas por minuto. O WordPress identifica cada linha pelo ID do Baserow. O status passa para Rascunho criado com um link de edição, ou Revisar com o motivo da validação. A publicação é manual pelo Gutenberg. Reaprovar atualiza os dados comerciais, título, características, referência e categoria do mesmo rascunho, preservando o conteúdo do editor. Produtos publicados ficam protegidos contra alterações pelo fluxo.

A stack ofertas-vitrine é gerenciada pela API do Dockhand no ambiente bart. O manifesto no painel usa os arquivos de /opt/ofertas-vitrine para os volumes de configuração e tema. O arquivo vps/curadoria.json guarda a definição do fluxo com referências a credenciais do n8n e IDs da instalação. As chaves ficam no n8n. A opção odb_import_user do WordPress identifica a conta de integração.

## Coleta e análise

O fluxo Coleta e análise com Gemini chama o serviço privado a cada minuto. A tabela Fontes aceita o catálogo do Eu Sou Barone e canais do YouTube por ID, @ ou endereço de canal. Marque Ativa para verificar a fonte a cada 30 minutos. Os filtros opcionais são palavras separadas por vírgulas. Para cada item do Barone, o coletor segue o redirecionador `/go/` até o anúncio exato, descarta o link de afiliado do criador e grava a oferta já selecionada, com origem Anúncio exato. O produto entra em Revisar. Quando o destino não indica um anúncio, o campo Resultado avisa. São até cinco itens por leitura. A primeira leitura considera os cinco primeiros itens numerados do Barone ou o vídeo mais recente compatível do feed do YouTube. O serviço guarda a posição da última leitura.

Para um vídeo avulso, cole o link em Referência original na tabela Produtos e use Coletado. Instagram, Facebook e TikTok dependem dos metadados públicos. Complete Legenda ou transcrição e Criador quando necessário. Vídeos públicos do YouTube têm análise limitada aos primeiros 120 segundos. O processamento envia ao Gemini o material da referência e o texto fornecido. As credenciais ficam na VPS em /opt/ofertas-vitrine/coleta.env, com GEMINI_API_KEY, BASEROW_TOKEN e COLETA_TOKEN. O fluxo usa a credencial Coleta privada no n8n.

A IA preenche campos editoriais vazios e registra evidências e dúvidas. Cada execução analisa até três itens. Analisado e Revisar exigem conferência humana. Para reprocessar, volte a Coletado. Quando a única evidência é o título de catálogo, a análise sugere o que verificar. O link comercial precisa ser obtido na conta de afiliado do Ofertas da Boa.

## Pesquisa de ofertas

Na visualização Pesquisa e comparação da tabela Produtos, consulte as buscas das três lojas e o resumo dos candidatos. O fluxo de coleta pesquisa um produto por execução, com intervalo de um dia por produto. Marque Pesquisar novamente para antecipar a busca. Produtos com anúncio exato, aprovados, arquivados e encaminhados ao WordPress ficam fora da pesquisa.

Na tabela Ofertas, confira o anúncio, a variação, o preço e a origem. Preços de índice são referências históricas. Frete, cupons, impostos e disponibilidade devem ser conferidos na loja. Em caso de dúvida, use a busca manual. Selecione apenas uma oferta. Com as credenciais ativas, a Shopee e o AliExpress podem gerar um link para o anúncio selecionado se o campo estiver vazio. Para o Mercado Livre, cole o link gerado na sua conta. O n8n transfere loja e link para a curadoria e preserva a aprovação manual. Para trocar, desmarque a oferta anterior e limpe o link na curadoria antes de selecionar a nova.

O coletor usa o arquivo privado coleta.env da VPS. A Shopee Afiliados requer SHOPEE_APP_ID e SHOPEE_APP_SECRET. AliExpress Portals requer ALIEXPRESS_APP_KEY, ALIEXPRESS_APP_SECRET e ALIEXPRESS_TRACKING_ID. O token opcional MELI_ACCESS_TOKEN habilita a consulta ao catálogo do Mercado Livre. Para essa loja, gere o link pelo Gerador de links do programa de afiliados. Depois de alterar as credenciais, reinicie o serviço coleta pelo Dockhand e solicite nova pesquisa.

Sem credenciais, a busca usa referências públicas indexadas para Mercado Livre e Shopee e os anúncios em BRL da página pública do AliExpress. Os resultados podem ser incompletos. O campo de afiliado fica reservado para links retornados pela conta do programa ou informados pelo operador.

## Links do Mercado Livre, um por linha

Na tabela Ofertas, abra a visão “1 · Colar links do Mercado Livre”. Ela mostra só anúncios escolhidos e ainda sem link.

1. Selecione as células de Página da loja e copie.
2. Cole no [gerador oficial](https://www.mercadolivre.com.br/afiliados/linkbuilder#hub), com a etiqueta ofertasdaboa. Ele aceitou 25 endereços por vez.
3. Use Copiar todos, selecione a primeira célula de Colar link do gerador e cole. O Baserow distribui um link por linha.

A cada minuto, o coletor abre cada link e confere se ele leva ao anúncio daquela linha, com a etiqueta ofertasdaboa. O link aceito vai para Link de afiliado próprio e a linha sai da visão. Se houver problema, o texto continua no campo e Resultado explica o motivo. Corrija só aquela linha. Escreva PAUSADO para anúncio pausado ou mantenha o aviso “Este produto não cumpre com os requisitos do Programa”. Esses casos vão para “2 · Pausados ou recusados”. Para tentar de novo, desmarque Anúncio pausado e marque Selecionar.

A tabela Lotes antigos (histórico) não é mais usada.

## Remover um produto

Entre em https://vitrine.ofertasdaboa.com.br com uma conta que possa excluir produtos. Cada cartão mostra o botão Remover, que envia o produto para a lixeira do WordPress e oferece Desfazer. O domínio público descarta cookies e nunca mostra o botão. Em até um minuto, o coletor consulta `/situacao` pela rede interna e muda a linha do Baserow para Arquivado. Restaurar pela lixeira também devolve a situação no Baserow. Arquivar no Baserow não retira o produto do site.

## Enriquecimento de rascunhos

A coleta processa até um rascunho por ciclo com status “Rascunho criado”, ID WordPress e uma única oferta selecionada e ativa. Loja e link próprio precisam coincidir. O coletor grava a ficha e a marca Curadoria v1 em Evidências. A linha volta temporariamente a Aprovado para passar pelo fluxo de importação do n8n. Anúncios exatos dispensam os textos da IA: só a foto conferida é enviada e vira a capa do rascunho. Depois da publicação, o status passa a Publicado. O WordPress exige o mesmo rascunho, vínculo, título e link. Preenche apenas campos editoriais vazios. O fluxo não publica. Confira o campo Resultado no Baserow e revise os dados sugeridos pela IA.

Quando disponível, MELI_ACCESS_TOKEN permite consultar o item MLB. Sem a ficha da loja, a análise usa os títulos aprovados e do anúncio. Para links meli.la, o coletor usa a foto principal do anúncio selecionado, lida pelo everything-helper. O código MLB (do anúncio ou da página de catálogo) precisa ser o da oferta, e o título e o preço precisam coincidir com o resumo da página. O EVERYTHING_HELPER_MCP_URL e o EVERYTHING_HELPER_MCP_TOKEN têm origem no Infisical, em VPS → prod → /containers/ofertas-da-boa, com cópia em coleta.env. A galeria do anúncio exige login e não é coletada. Na falta dessa foto, usa a do catálogo do Barone próxima ao número do item, que pode ser de outro produto. Em Produtos → Editar, abra “Curadoria • fontes e imagens”. Confira a variante e a permissão de uso antes de importar. Uma conta com permissão de upload pode converter em WebP, preencher a capa e incluir as demais em Mais fotos. Os arquivos da biblioteca podem ter URL pública mesmo com o produto em rascunho.

Para vídeo local autorizado, use em fry.lan `python3 vps/quadros.py video.mp4 pasta-nova`. Requer ffmpeg e ffprobe. Gera até cinco quadros representativos dos primeiros dois minutos e registra a origem. Revise os arquivos e use a biblioteca do WordPress. Esta ferramenta funciona separadamente do n8n.

Testes do coletor com `python3 -B -m unittest discover -s vps`.

## Fotos no cartão

Com o mouse sobre o cartão, as fotos giram sozinhas. Ao clicar na foto, ela abre ampliada, com as miniaturas do produto empilhadas ao lado, o nome e os botões das lojas. A capa e as fotos de Mais fotos entram na lista. O acesso à loja fica no nome e nos botões. A página do link curto mostra só a foto principal do anúncio. A segunda imagem dessa página pertence a uma recomendação e não deve ser usada.
