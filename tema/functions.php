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
    }
});

add_action('enqueue_block_editor_assets', function () {
    wp_enqueue_script('ofertas-editor', get_theme_file_uri('editor.js'), [
        'wp-blocks', 'wp-block-editor', 'wp-components', 'wp-editor', 'wp-element',
        'wp-plugins', 'wp-data', 'wp-core-data',
    ], filemtime(__DIR__.'/editor.js'), true);
});

require_once __DIR__.'/catalogo.php';
require_once __DIR__.'/boas-vindas.php';
require_once __DIR__.'/remover.php';
require_once __DIR__.'/cartao.php';
