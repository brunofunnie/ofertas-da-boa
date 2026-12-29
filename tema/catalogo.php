<?php
defined('ABSPATH') || exit;

// A mesma instalação atende o front público e o editor protegido por Access.
if (($_SERVER['HTTP_HOST'] ?? '') === 'ofertasdaboa.com.br') {
    foreach (['home','siteurl'] as $option) {
        add_filter('option_'.$option, static fn() => 'https://ofertasdaboa.com.br', 99);
    }
    add_filter('rest_authentication_errors', static fn() => new WP_Error('privado', 'API privada', ['status'=>403]));
    add_filter('content_url', static fn($url) => str_replace(
        'https://vitrine.ofertasdaboa.com.br/', 'https://ofertasdaboa.com.br/', $url
    ));
    add_filter('upload_dir', static function ($paths) {
        foreach (['url','baseurl'] as $key) {
            $paths[$key] = str_replace('https://vitrine.ofertasdaboa.com.br/', 'https://ofertasdaboa.com.br/', $paths[$key]);
        }
        return $paths;
    });
    add_filter('the_content', static fn($html) => str_replace(
        'https://vitrine.ofertasdaboa.com.br/wp-content/uploads/',
        'https://ofertasdaboa.com.br/wp-content/uploads/', $html
    ));
}

add_action('wp_enqueue_scripts', function () {
    wp_enqueue_script('catalogo', get_theme_file_uri('catalogo.js'), [], filemtime(__DIR__.'/catalogo.js'), true);
});

add_action('pre_get_posts', function ($q) {
    if (is_admin() || !$q->is_main_query() || !($q->is_home() || $q->is_archive() || $q->is_search())) return;
    $q->set('posts_per_page', 6);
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
    ob_start(); ?>
    <a class="marca" href="<?= esc_url(home_url('/')) ?>"><img width="250" height="48" src="<?= esc_url(get_theme_file_uri('logo-inversa.svg')) ?>" alt="Ofertas da Boa"></a>
    <nav aria-label="Explorar categorias">
        <strong>Explorar</strong>
        <a href="<?= esc_url(home_url('/')) ?>" <?= is_home() ? 'aria-current="page"' : '' ?>><i></i>Todos os achados</a>
        <?php foreach (get_categories(['orderby'=>'count','order'=>'DESC']) as $cat):
            $posts = get_posts(['cat'=>$cat->term_id,'numberposts'=>1,'meta_key'=>'_thumbnail_id']);
            $thumb = $posts ? get_the_post_thumbnail($posts[0], 'thumbnail', ['alt'=>'']) : ''; ?>
            <a href="<?= esc_url(get_category_link($cat)) ?>" <?= is_category($cat) ? 'aria-current="page"' : '' ?>>
                <?= $thumb ?: '<i></i>' ?><?= esc_html($cat->name) ?>
            </a>
        <?php endforeach ?>
    </nav>
    <?php return ob_get_clean();
}

function odb_filtros() {
    $alpha = ($_GET['ordem'] ?? '') === 'nome';
    $base = remove_query_arg(['ordem','paged'], get_pagenum_link(1, false));
    ob_start(); ?>
    <div class="filtros">
        <details class="ordem"><summary><?= $alpha ? 'Nome A–Z' : 'Mais recentes' ?> ↓</summary>
            <div><a href="<?= esc_url($base) ?>">Mais recentes</a>
            <a href="<?= esc_url(add_query_arg('ordem','nome',$base)) ?>">Nome A–Z</a></div>
        </details>
        <nav aria-label="Seleções">
            <a href="<?= esc_url(home_url('/')) ?>" <?= is_home() ? 'aria-current="page"' : '' ?>>Tudo</a>
            <?php foreach (get_tags(['orderby'=>'name']) as $tag): ?>
                <a href="<?= esc_url(get_tag_link($tag)) ?>" <?= is_tag($tag) ? 'aria-current="page"' : '' ?>><?= esc_html($tag->name) ?></a>
            <?php endforeach ?>
        </nav>
    </div>
    <?php return ob_get_clean();
}

function odb_ajuda() {
    return '<details><summary>Lojas parceiras</summary><div>As ofertas indicam a loja de destino. Os exemplos do catálogo abrem uma busca no Mercado Livre.</div></details>
    <details><summary>Como escolher</summary><div>Abra um produto, compare as características e confira o preço, o frete e a disponibilidade na loja antes de comprar.</div></details>';
}

add_action('init', function () {
    foreach (['explorar','filtros','ajuda'] as $name) {
        register_block_type('ofertas/'.$name, [
            'api_version'=>3, 'render_callback'=>'odb_'.$name, 'supports'=>['html'=>false],
        ]);
    }
});

add_filter('render_block_core/post-featured-image', function ($html, $attrs, $block) {
    $id = $block->context['postId'] ?? get_the_ID();
    if ((vitrine_links($id, 'ofertas')[0][0] ?? '') !== 'Mercado Livre (busca de exemplo)') return $html;
    return str_replace('</figure>', '<span class="demo">Exemplo</span></figure>', $html);
}, 10, 3);

add_action('wp_head', function () {
    if (!has_site_icon()) {
        echo '<link rel="icon" type="image/svg+xml" href="'.esc_url(get_theme_file_uri('selo.svg')).'">';
    }
});
