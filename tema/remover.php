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
    wp_enqueue_script('remover', get_theme_file_uri('remover.js'), [], filemtime(__DIR__.'/remover.js'), true);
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

// O coletor consulta esta lista pela rede interna e atualiza o Baserow.
add_action('rest_api_init', static function () {
    register_rest_route('ofertas/v1', '/situacao', [
        'methods' => 'GET', 'permission_callback' => '__return_true',
        'callback' => static function () {
            global $wpdb;
            $linhas = $wpdb->get_results("SELECT m.meta_value AS linha, p.post_status AS situacao
                FROM {$wpdb->postmeta} m JOIN {$wpdb->posts} p ON p.ID = m.post_id
                WHERE m.meta_key = '_odb_linha' AND p.post_type = 'post'");
            return (object) array_column($linhas, 'situacao', 'linha');
        },
    ]);
});
