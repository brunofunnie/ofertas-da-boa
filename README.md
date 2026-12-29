# Ofertas da Boa

Vitrine WordPress com MySQL 8.4. O Docker Compose mantém dois volumes, um para os arquivos do WordPress e outro para o banco. O tema em `tema/` é montado diretamente no serviço.

## Instalação local

1. Crie um arquivo `.env` com `MYSQL_PASSWORD` aleatório. O endereço padrão é 127.0.0.1. Para a rede local, defina também `LAN_IP` com o IPv4 da máquina.
2. Execute `docker compose up -d` e conclua a instalação em `http://IP:8321/` pelo endereço que será usado para acessar o site. Selecione Português do Brasil.
3. Em Aparência → Temas, ative Ofertas da Boa. Remova o post padrão do WordPress.
4. Para importar os oito exemplos com fotos do Unsplash e links de busca, execute `docker compose run --rm -T cli wp eval-file - < exemplos.php`.

## Catálogo

Em Produtos → Adicionar produto, escolha a categoria, a imagem destacada e o resumo. Use blocos para o texto e a galeria. Na barra lateral do Gutenberg, em Produto → Detalhes da vitrine, informe características, lojas e links de afiliado. Para vídeos, inclua o autor e o link original. O WordPress incorpora vídeos de provedores compatíveis. Fixe o produto para destacá-lo na página inicial. Use Rascunho para preparar uma oferta antes de publicar.

Para parar, use `docker compose stop`. Para iniciar novamente, use `docker compose up -d`. O conteúdo cadastrado fica nos volumes locais e precisa de backup separado do tema.

## Editor do site

Em Aparência → Editor, abra Modelos para editar a página inicial, a página de produto (post individual), os arquivos de categoria e a busca. O bloco de consulta dos destaques exibe os produtos fixos. A parte “Grade e cartões de produtos” controla os cartões usados na página inicial, nas categorias e na busca. As partes de modelo também incluem o cabeçalho e o rodapé.

No modelo de produto, os blocos Links de afiliado, Características e Vídeos com crédito usam os dados do produto atual. Mova os blocos para alterar a posição dessas seções. As alterações salvas no Editor do site ficam no banco do WordPress e têm prioridade sobre os arquivos do tema.

## Curadoria na VPS

Na tabela Produtos do Baserow, preencha Produto, Loja e Link de afiliado próprio (HTTPS). Se houver uma referência, preencha também Criador e Referência original. A descrição inicial, as características e a categoria seguem para o WordPress. O operador confere a titularidade do link antes de marcar Aprovado.

O fluxo Curadoria → Rascunhos no n8n consulta até 20 linhas aprovadas por minuto. O WordPress identifica cada linha pelo ID do Baserow. O status passa para Rascunho criado com um link de edição, ou Revisar com o motivo da validação. A publicação é manual pelo Gutenberg. Reaprovar atualiza os dados comerciais, título, características, referência e categoria do mesmo rascunho, preservando o conteúdo do editor. Produtos publicados ficam protegidos contra alterações pelo fluxo.

A stack ofertas-vitrine é gerenciada pela API do Dockhand no ambiente bart. O manifesto no painel usa os arquivos de /opt/ofertas-vitrine para os volumes de configuração e tema. O arquivo vps/curadoria.json guarda a definição do fluxo com referências a credenciais do n8n e IDs da instalação. As chaves ficam no n8n. A opção odb_import_user do WordPress identifica a conta de integração.
