# Ofertas da Boa

Vitrine de afiliados em Node.js 24 ou superior com SQLite. Use uma senha exclusiva em ADMIN_PASSWORD e execute npm start. A vitrine abre em http://localhost:8000 e o painel em /admin com usuário admin. Sem senha configurada o painel fica bloqueado.

O primeiro acesso ao banco cria oito produtos de demonstração com fotos do Unsplash e links de busca. No painel, substitua as ofertas pelos links de afiliado, revise os textos e fotos ou remova os exemplos em lote. A primeira foto é a capa. Marque Publicado para exibir o produto e Destaque para incluí-lo no carrossel. As categorias são criadas ao salvar o nome no produto. Informe autor e URL original para vídeos. O YouTube tem player incorporado e outras plataformas abrem na origem.

O comando docker compose up --build usa um volume local. Na produção, configure ADMIN_PASSWORD no ambiente da stack do Dockhand antes de publicar a main com compose.prod.yaml. Sirva o painel via HTTPS. O volume existente recebe /data/vitrine.sqlite3, que inclui fotos enviadas e catálogo. Para backup, use o backup online do SQLite ou copie o arquivo com o serviço parado. O banco legado ofertas.sqlite3 fica independente.
