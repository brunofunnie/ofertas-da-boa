<?php
defined('ABSPATH') || exit;

// A mesma instalação atende o front público e o editor protegido por Access.
if (($_SERVER['HTTP_HOST'] ?? '') === 'ofertasdaboa.com.br') {
    foreach (['home','siteurl'] as $option) {
        add_filter('option_'.$option, static fn() => 'https://ofertasdaboa.com.br', 99);
    }
    add_filter('rest_authentication_errors', static fn() => new WP_Error('privado', 'API privada', ['status'=>403]));
    add_filter('content_url', static fn($url) => str_replace(
        'https://painel.ofertasdaboa.com.br/', 'https://ofertasdaboa.com.br/', $url
    ));
    add_filter('upload_dir', static function ($paths) {
        foreach (['url','baseurl'] as $key) {
            $paths[$key] = str_replace('https://painel.ofertasdaboa.com.br/', 'https://ofertasdaboa.com.br/', $paths[$key]);
        }
        return $paths;
    });
    add_filter('the_content', static fn($html) => str_replace(
        'https://painel.ofertasdaboa.com.br/wp-content/uploads/',
        'https://ofertasdaboa.com.br/wp-content/uploads/', $html
    ));
}

add_action('wp_enqueue_scripts', function () {
    wp_enqueue_script('catalogo', get_theme_file_uri('catalogo.js'), [], filemtime(__DIR__.'/catalogo.js'), true);
});

add_action('pre_get_posts', function ($q) {
    if (is_admin() || !$q->is_main_query() || !($q->is_home() || $q->is_archive() || $q->is_search())) return;
    $q->set('posts_per_page', 24);
    $q->set('ignore_sticky_posts', true);
    if (($_GET['ordem'] ?? '') === 'nome') {
        $q->set('orderby', 'title');
        $q->set('order', 'ASC');
    } else {
        $q->set('orderby', ['date'=>'DESC', 'ID'=>'DESC']);
    }
});

add_action('template_redirect', function () {
    if (!is_search() || !get_search_query(false)) return;
    $category = get_term_by('name', get_search_query(false), 'category');
    if ($category) {
        wp_safe_redirect(get_category_link($category));
        exit;
    }
});

function odb_explorar() {
    $categoriaAtual = is_category() ? (int) get_queried_object_id() : 0;
    ob_start(); ?>
    <a class="marca" href="<?= esc_url(home_url('/')) ?>"><img width="250" height="48" src="<?= esc_url(get_theme_file_uri('logo-inversa.svg')) ?>" alt="Ofertas da Boa"></a>
    <nav aria-label="Explorar categorias">
        <strong>Explorar</strong>
        <a href="<?= esc_url(home_url('/')) ?>" <?= is_home() ? 'aria-current="page"' : '' ?>><i></i>Todos os achados</a>
        <?php foreach (get_categories(['orderby'=>'name','order'=>'ASC','exclude'=>[(int)get_option('default_category')]]) as $cat):
            $posts = get_posts(['cat'=>$cat->term_id,'numberposts'=>1,'meta_key'=>'_thumbnail_id']);
            $thumb = $posts ? get_the_post_thumbnail($posts[0], 'thumbnail', ['alt'=>'']) : ''; ?>
            <a href="<?= esc_url(get_category_link($cat)) ?>" <?= $categoriaAtual === (int) $cat->term_id ? 'aria-current="page"' : '' ?>>
                <?= $thumb ?: '<i></i>' ?><?= esc_html($cat->name) ?>
            </a>
        <?php endforeach ?>
    </nav>
    <?php return ob_get_clean();
}

function odb_filtros() {
    $alpha = ($_GET['ordem'] ?? '') === 'nome';
    $tagAtual = is_tag() ? (int) get_queried_object_id() : 0;
    $base = remove_query_arg(['ordem','paged'], get_pagenum_link(1, false));
    ob_start(); ?>
    <div class="filtros">
        <details class="ordem"><summary><?= $alpha ? 'Nome A–Z' : 'Mais recentes' ?> ↓</summary>
            <div><a href="<?= esc_url($base) ?>">Mais recentes</a>
            <a href="<?= esc_url(add_query_arg('ordem','nome',$base)) ?>">Nome A–Z</a></div>
        </details>
        <nav aria-label="Seleções">
            <a href="<?= esc_url(home_url('/')) ?>" <?= is_home() ? 'aria-current="page"' : '' ?>>Tudo</a>
            <?php foreach (get_tags(['orderby'=>'name','order'=>'ASC']) as $tag): ?>
                <a href="<?= esc_url(get_tag_link($tag)) ?>" <?= $tagAtual === (int) $tag->term_id ? 'aria-current="page"' : '' ?>><?= esc_html($tag->name) ?></a>
            <?php endforeach ?>
        </nav>
    </div>
    <?php return ob_get_clean();
}

function odb_ajuda() {
    return '<details><summary>Lojas parceiras</summary><div>Cada produto mostra em qual loja a compra é feita. Podemos receber uma comissão, sem custo extra para você.</div></details>
    <details><summary>Como escolher</summary><div>Toque na foto para ampliar e no botão para abrir a oferta. Confira o preço, o frete e a disponibilidade na loja antes de comprar.</div></details>';
}

function odb_selos() {
    if (!function_exists('odb_precos_faixas') || !function_exists('odb_selo_html')) return '';
    $faixas = odb_precos_faixas();
    if (!$faixas) return '';
    $ativo = function_exists('odb_selo_atual') ? odb_selo_atual() : '';
    $base = remove_query_arg(['selo', 'paged', 'ordem'], get_pagenum_link(1, false));
    ob_start(); ?>
    <nav class="odb-selos" aria-label="Filtrar por preço">
        <span class="odb-selos-rotulo">Por preço</span>
        <?php foreach ($faixas as $faixa):
            $slug = (string) ($faixa['slug'] ?? '');
            if ($slug === '') continue;
            $url = add_query_arg('selo', $slug, $base); ?>
            <a class="odb-selo-filtro" href="<?= esc_url($url) ?>" <?= $ativo === $slug ? 'aria-current="page"' : '' ?>><?= odb_selo_html($faixa) ?></a>
        <?php endforeach; ?>
        <?php if ($ativo !== ''): ?><a class="odb-selos-limpar" href="<?= esc_url($base) ?>">Ver todos os preços</a><?php endif; ?>
    </nav>
    <?php return ob_get_clean();
}

add_action('init', function () {
    foreach (['explorar','filtros','ajuda','selos'] as $name) {
        register_block_type('ofertas/'.$name, [
            'api_version'=>3, 'render_callback'=>'odb_'.$name, 'supports'=>['html'=>false],
        ]);
    }
});

add_action('wp_head', function () {
    if (!has_site_icon()) {
        echo '<link rel="icon" type="image/svg+xml" href="'.esc_url(get_theme_file_uri('selo.svg')).'">';
    }
});
