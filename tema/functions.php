<?php
defined('ABSPATH') || exit;

add_action('after_setup_theme', function () {
    add_theme_support('title-tag');
    add_theme_support('post-thumbnails');
    add_theme_support('responsive-embeds');
    add_theme_support('html5', ['gallery', 'caption', 'search-form', 'style', 'script']);
});

add_action('wp_enqueue_scripts', function () {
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

add_action('add_meta_boxes_post', function () {
    add_meta_box('vitrine', 'Detalhes da vitrine', function ($post) {
        wp_nonce_field('editar_vitrine', 'vitrine_token');
        echo '<p>Use a imagem destacada como capa e o resumo como chamada. Para aparecer no topo da vitrine, marque o produto como fixo.</p>';
        echo '<label>Características (uma por linha)<textarea class="widefat" rows="4" name="caracteristicas">'.esc_textarea(get_post_meta($post->ID, '_caracteristicas', true)).'</textarea></label>';
        foreach (['ofertas' => 'Loja', 'videos' => 'Autor ou canal'] as $key => $label) {
            echo '<h3>'.($key === 'ofertas' ? 'Links de afiliado' : 'Vídeos com crédito').'</h3>';
            $rows = vitrine_links($post->ID, $key);
            $rows[] = ['', ''];
            foreach ($rows as $i => [$name, $url]) { ?>
                <p style="display:flex;gap:8px;flex-wrap:wrap">
                    <input name="<?= $key ?>[<?= $i ?>][]" placeholder="<?= $label ?>" aria-label="<?= $label ?>" value="<?= esc_attr($name) ?>">
                    <input style="flex:1" type="url" name="<?= $key ?>[<?= $i ?>][]" placeholder="https://…" aria-label="Link" value="<?= esc_attr($url) ?>">
                    <button type="button" class="button" onclick="this.parentNode.querySelectorAll('input').forEach(input=>input.value='')">Limpar</button>
                </p>
            <?php } ?>
            <button class="button" type="button" data-index="<?= count($rows) ?>" onclick="
                const row=this.previousElementSibling.cloneNode(true);
                const index=this.dataset.index++;
                row.querySelectorAll('input').forEach(input=>{
                    input.name=input.name.replace(/\[\d+\]/,'['+index+']');
                    input.value='';
                });
                this.before(row);
                row.querySelector('input').focus()">Adicionar linha</button>
        <?php }
    }, 'post', 'normal', 'high');
});

add_action('save_post_post', function ($id) {
    if (!wp_verify_nonce($_POST['vitrine_token'] ?? '', 'editar_vitrine') ||
        !current_user_can('edit_post', $id) || wp_is_post_autosave($id)) return;
    update_post_meta($id, '_caracteristicas', sanitize_textarea_field(wp_unslash($_POST['caracteristicas'] ?? '')));
    foreach (['ofertas', 'videos'] as $key) {
        $rows = [];
        foreach (wp_unslash($_POST[$key] ?? []) as $row) {
            $name = sanitize_text_field($row[0] ?? '');
            $url = esc_url_raw($row[1] ?? '', ['https', 'http']);
            if ($name && $url) $rows[] = [$name, $url];
        }
        update_post_meta($id, '_vitrine_'.$key, $rows);
    }
});

add_action('pre_get_posts', function ($query) {
    if (!is_admin() && $query->is_main_query() && $query->is_search()) {
        $query->set('post_type', 'post');
    }
});
