<?php
defined('ABSPATH') || exit;

add_action('after_setup_theme', function () {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support('responsive-embeds');
    add_theme_support('html5', ['gallery', 'caption', 'search-form', 'style', 'script']);
});

add_action('enqueue_block_assets', function () {
    wp_enqueue_style('vitrine', get_stylesheet_uri(), [], filemtime(__DIR__.'/style.css'));
});

add_filter('post_type_labels_post', function ($labels) {
    $labels->name = $labels->menu_name = 'Produtos';
    $labels->singular_name = 'Produto';
    $labels->all_items = 'Todos os produtos';
    $labels->add_new = $labels->add_new_item = 'Adicionar produto';
    $labels->edit_item = 'Editar produto';
    $labels->featured_image = 'Foto de capa';
    return $labels;
});

function vitrine_links($id, $key) {
    return (array) (get_post_meta($id, '_vitrine_'.$key, true) ?: []);
}

add_action('pre_get_posts', function ($query) {
    if (!is_admin() && $query->is_main_query() && $query->is_search()) {
        $query->set('post_type', 'post');
    }
});

add_action('init', function () {
    $links = [
        'type' => 'array',
        'items' => [
            'type' => 'array', 'minItems' => 2, 'maxItems' => 2,
            'items' => ['type' => 'string'],
        ],
    ];
    foreach (['ofertas', 'videos', 'caracteristicas'] as $key) {
        $text = $key === 'caracteristicas';
        register_post_meta('post', $text ? '_caracteristicas' : '_vitrine_'.$key, [
            'type' => $text ? 'string' : 'array',
            'default' => $text ? '' : [],
            'single' => true,
            'show_in_rest' => $text ? true : ['schema' => $links],
            'auth_callback' => static function ($allowed, $meta, $id) {
                return current_user_can('edit_post', $id);
            },
        ]);
        register_block_type('ofertas/'.$key, [
            'api_version' => 3,
            'uses_context' => ['postId', 'postType'],
            'supports' => [
                'html' => false,
                'color' => ['text' => true, 'background' => true],
                'spacing' => ['margin' => true, 'padding' => true],
            ],
            'render_callback' => static function ($attrs, $content, $block) use ($key) {
                $id = $block->context['postId'] ?? get_the_ID();
                if (!$id) return '';
                $html = '';
                if ($key === 'caracteristicas') {
                    $specs = trim(get_post_meta($id, '_caracteristicas', true));
                    if (!$specs) return '';
                    $html = '<h2>Características</h2>';
                    foreach (explode("\n", $specs) as $line) {
                        $html .= '<div class="spec">'.esc_html($line).'</div>';
                    }
                } else {
                    foreach (vitrine_links($id, $key) as [$name, $link]) {
                        if (!preg_match('~^https?://~i', $link)) continue;
                        $url = esc_url($link, ['http', 'https']);
                        if (!$url || !trim($name)) continue;
                        if ($key === 'ofertas') {
                            $html .= '<a class="partner wp-element-button" target="_blank" rel="sponsored noopener" href="'.$url.'">Ver oferta · '.esc_html($name).' ↗</a>';
                        } else {
                            if ($url === 'https://www.instagram.com/eusoubarone/') {
                                $html .= '<p>Fonte: <a target="_blank" rel="noopener" href="'.$url.'">'.esc_html($name).' ↗</a></p>';
                                continue;
                            }
                            $html .= '<h2>Vídeo de '.esc_html($name).'</h2>';
                            $html .= $GLOBALS['wp_embed']->shortcode(['discover' => false], esc_url_raw($link, ['http','https']));
                            $html .= '<p><a target="_blank" rel="noopener" href="'.$url.'">Ver na origem · '.esc_html($name).' ↗</a></p>';
                        }
                    }
                    if (!$html) return '';
                    if ($key === 'ofertas') $html .= '<small>Confira preço, frete e disponibilidade na loja parceira.</small>';
                }
                return '<div '.get_block_wrapper_attributes().'>'.$html.'</div>';
            },
        ]);
    }
});

add_action('enqueue_block_editor_assets', function () {
    wp_enqueue_script('ofertas-editor', get_theme_file_uri('editor.js'), [
        'wp-blocks', 'wp-block-editor', 'wp-components', 'wp-editor', 'wp-element',
        'wp-plugins', 'wp-data', 'wp-core-data',
    ], filemtime(__DIR__.'/editor.js'), true);
});

require_once __DIR__.'/curadoria.php';
require_once __DIR__.'/catalogo.php';
require_once __DIR__.'/precos.php';
