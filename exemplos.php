<?php
if (!defined('WP_CLI') || !WP_CLI) exit;
require_once ABSPATH.'wp-admin/includes/image.php';
require_once ABSPATH.'wp-admin/includes/file.php';
require_once ABSPATH.'wp-admin/includes/media.php';

$items = [
    ['Fone de ouvido sem fio','Eletrônicos','Mais liberdade para ouvir música, trabalhar e curtir seus podcasts favoritos.','O formato over-ear envolve as orelhas. Para sessões longas, compare o peso, a pressão da haste e o material das almofadas. Se participa de reuniões, confira também o microfone e a compatibilidade com seu computador.',"Conexão Bluetooth\nFormato over-ear"],
    ['Tênis Nike vermelho','Esporte','Um toque de cor para a caminhada e o dia a dia.','Antes de escolher a numeração, meça o pé do calcanhar ao dedo mais longo. Compare com a tabela do modelo e reserve espaço na ponta para os dedos.',"Fechamento com cadarço\nCor vermelha"],
    ['Relógio minimalista branco','Acessórios','Um mostrador discreto para o dia a dia.','Compare o diâmetro da caixa e o tamanho da pulseira com um relógio que você já usa. Confirme a resistência à água indicada pelo fabricante.',"Caixa redonda\nPulseira branca"],
    ['Chanel N°5 Eau de Parfum','Beleza','Uma fragrância floral clássica com notas de rosa e jasmim.','Experimente a fragrância na pele e aguarde a evolução das notas de fundo. Confira a concentração, o volume do frasco e a procedência na loja.',"Família floral\nEau de Parfum"],
    ['Café especial em grãos','Casa','Ajuste a moagem ao seu método de preparo.','Observe a data de torra. Para filtro de papel, comece com moagem média e ajuste conforme o tempo de extração e o sabor.',"Em grãos\nMoagem antes do preparo"],
    ['Teclado compacto','Eletrônicos','Mais espaço para o mouse na mesa de trabalho.','O tamanho reduzido dispensa o bloco numérico lateral. Para digitar em português, confira a disposição das teclas e o padrão ABNT2.',"Perfil baixo\nAcabamento branco"],
    ['Câmera instantânea retrô','Eletrônicos','Fotografias impressas para guardar e compartilhar.','Antes de escolher a câmera, confira o formato do filme e a disponibilidade dos cartuchos. Divida o preço do pacote pela quantidade de poses para estimar o custo de cada foto.',"Filme instantâneo\nRevelação física"],
    ['Garrafa reutilizável','Esporte','Água por perto durante todo o treino.','Confira o diâmetro da base para usar a garrafa no suporte da bicicleta e a largura da boca para facilitar a limpeza.',"Tampa de rosca\nCor verde"]
];
foreach (array_reverse($items, true) as $i => [$title,$cat,$summary,$body,$specs]) {
    if (post_exists($title, '', '', 'post')) continue;
    $term = term_exists($cat, 'category') ?: wp_insert_term($cat, 'category');
    $id = wp_insert_post([
        'post_title'=>$title, 'post_excerpt'=>$summary, 'post_status'=>'publish',
        'post_category'=>[(int)$term['term_id']],
        'post_content'=>"<!-- wp:heading --><h2 class=\"wp-block-heading\">Sobre o produto</h2><!-- /wp:heading -->\n<!-- wp:paragraph --><p>$body</p><!-- /wp:paragraph -->",
        'meta_input'=>['_caracteristicas'=>$specs, '_vitrine_ofertas'=>[['Mercado Livre (busca de exemplo)', 'https://lista.mercadolivre.com.br/'.sanitize_title($title)]]]
    ], true);
    if (is_wp_error($id)) WP_CLI::error($id);
    $file = wp_tempnam();
    copy(get_template_directory()."/fotos/$i.jpg", $file);
    $image = media_handle_sideload(['name'=>sanitize_title($title).'.jpg', 'tmp_name'=>$file], $id);
    if (is_wp_error($image)) WP_CLI::error($image);
    update_post_meta($image, '_wp_attachment_image_alt', $title);
    set_post_thumbnail($id, $image);
    $tags = [
        'Para o dia a dia' => [0, 1, 4, 7],
        'Para presentear' => [2, 3, 6],
        'Para trabalhar' => [0, 5],
    ];
    foreach ($tags as $tag => $indices) {
        if (in_array($i, $indices, true)) wp_add_post_tags($id, [$tag]);
    }
}
