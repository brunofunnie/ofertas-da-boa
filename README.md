# Ofertas da Boa

Vitrine WordPress com MySQL 8.4. O Docker Compose mantém dois volumes, um para os arquivos do WordPress e outro para o banco. O tema em `tema/` é montado diretamente no serviço.

## Instalação local

1. Crie um arquivo `.env` com `MYSQL_PASSWORD` aleatório. O endereço padrão é 127.0.0.1. Para a rede local, defina também `LAN_IP` com o IPv4 da máquina.
2. Execute `docker compose up -d` e conclua a instalação em `http://IP:8321/` pelo endereço que será usado para acessar o site. Selecione Português do Brasil.
3. Em Aparência → Temas, ative Ofertas da Boa. Remova o post padrão do WordPress.
4. Para importar os oito exemplos com fotos do Unsplash e links de busca, execute `docker compose run --rm -T cli wp eval-file - < exemplos.php`.

## Catálogo

Em Produtos → Adicionar produto, escolha a categoria, a imagem destacada e o resumo. Use blocos para o texto e a galeria. Em Detalhes da vitrine, informe características, lojas e links de afiliado. Para vídeos, inclua o autor e o link original. O WordPress incorpora vídeos de provedores compatíveis. Fixe o produto para destacá-lo na página inicial. Use Rascunho para preparar uma oferta antes de publicar.

Para parar, use `docker compose stop`. Para iniciar novamente, use `docker compose up -d`. O conteúdo cadastrado fica nos volumes locais e precisa de backup separado do tema.
