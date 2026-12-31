<?php
defined('ABSPATH') || exit;

// Remover um produto pelo próprio cartão. Só existe no endereço interno, com login.
function odb_pode_remover($id) {
    return is_user_logged_in() && get_post_type($id) === 'post' && current_user_can('delete_post', $id);
}

function odb_botao_remover($id) {
    if (!odb_pode_remover($id) || is_admin() || (defined('REST_REQUEST') && REST_REQUEST)) return '';
    return '<button type="button" class="remover" data-id="'.(int) $id.'" aria-label="'.
        esc_attr('Remover do site: '.get_the_title($id)).'">Remover</button>';
}

add_action('wp_enqueue_scripts', static function () {
    if (!current_user_can('delete_published_posts')) return;
    wp_enqueue_script('confirmar', get_theme_file_uri('confirmar.js'), [], filemtime(__DIR__.'/confirmar.js'), true);
    wp_enqueue_script('remover', get_theme_file_uri('remover.js'), ['confirmar'], filemtime(__DIR__.'/remover.js'), true);
    wp_localize_script('remover', 'odbRemover', [
        'url' => admin_url('admin-ajax.php'), 'nonce' => wp_create_nonce('odb-remover'),
    ]);
});

// Vai para a lixeira. Desfazer devolve o produto à situação anterior.
add_action('wp_ajax_odb_remover', static function () {
    check_ajax_referer('odb-remover');
    $id = absint($_POST['produto'] ?? 0);
    if (!$id || !odb_pode_remover($id)) wp_send_json_error('Acesso negado.', 403);
    if (($_POST['acao'] ?? '') === 'desfazer') {
        add_filter('wp_untrash_post_status', 'wp_untrash_post_set_previous_status', 10, 3);
        $ok = get_post_status($id) === 'trash' && wp_untrash_post($id);
    } else {
        $ok = get_post_status($id) === 'trash' || wp_trash_post($id);
    }
    $ok ? wp_send_json_success(get_post_status($id)) : wp_send_json_error('Não foi possível concluir.');
});
