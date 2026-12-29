<?php
defined('ABSPATH') || exit;

require_once __DIR__.'/enriquecimento.php';

add_action('rest_api_init', function () {
    register_rest_route('ofertas/v1', '/rascunho', [
        'methods' => 'POST',
        'permission_callback' => static function () {
            return current_user_can('edit_posts')
                && get_current_user_id() === (int) get_option('odb_import_user');
        },
        'callback' => 'odb_importar_rascunho',
    ]);
});

function odb_importar_rascunho(WP_REST_Request $request) {
    global $wpdb;
    $row = $request->get_json_params();
    $id = absint($row['id'] ?? 0);
    $name = sanitize_text_field($row['Produto'] ?? '');
    $store = sanitize_text_field($row['Loja'] ?? '');
    $link = trim($row['Link de afiliado próprio'] ?? '');
    $source = trim($row['Referência original'] ?? '');
    if (str_starts_with($source, 'https://eusoubarone.link/')) {
        $source = 'https://www.instagram.com/eusoubarone/';
    }
    $creator = sanitize_text_field($row['Criador'] ?? '');
    $review = static fn($message) => ['ok' => false, 'message' => $message];

    if (!$id || ($row['Status']['value'] ?? '') !== 'Aprovado') {
        return $review('A linha precisa estar aprovada.');
    }
    if (preg_match('/(^|\.)eusoubarone\.link$/i', (string) wp_parse_url($link, PHP_URL_HOST))) {
        return $review('Use o seu próprio link comercial da loja, não o catálogo do criador.');
    }
    if (!$name || !$store || !wp_http_validate_url($link) || !str_starts_with($link, 'https://') || $link === $source) {
        return $review('Preencha produto, loja e um link de afiliado HTTPS diferente da referência.');
    }
    if (($source || $creator) && (!$creator || !wp_http_validate_url($source))) {
        return $review('Informe o link original e o nome do criador juntos.');
    }

    // Serializa novas tentativas da mesma linha, inclusive após falha no retorno ao Baserow.
    $lock = 'odb_curadoria_'.$id;
    if (!$wpdb->get_var($wpdb->prepare('SELECT GET_LOCK(%s, 5)', $lock))) {
        return new WP_Error('ocupado', 'Importação em andamento.', ['status' => 503]);
    }
    try {
        $slug = 'curadoria-'.$id;
        $post_id = (int) $wpdb->get_var($wpdb->prepare(
            "SELECT ID FROM {$wpdb->posts} WHERE post_author=%d AND post_type='post' AND post_name=%s LIMIT 1",
            get_current_user_id(), $slug
        ));
        $known = get_posts([
            'post_type' => 'post', 'post_status' => array_keys(get_post_stati()),
            'meta_key' => '_odb_linha', 'meta_value' => $id, 'fields' => 'ids', 'numberposts' => 1,
        ]);
        $post_id = $known[0] ?? $post_id;
        if (!empty($row['ID WordPress']) && (int) $row['ID WordPress'] !== $post_id) {
            return $review('Confira o ID WordPress vinculado a esta linha.');
        }
        if ($post_id && (get_post_status($post_id) !== 'draft' || !current_user_can('edit_post', $post_id))) {
            return $review('Produto já publicado ou fora dos rascunhos da integração.');
        }
        if (preg_match('/^Curadoria v1 \| (.+)$/m', $row['Evidências'] ?? '', $match)
            && (!get_post_meta($post_id, '_odb_revisao', true) || ($row['Resultado'] ?? '') === 'Complemento automático pendente.')) {
            return odb_complementar($post_id, $row, json_decode($match[1], true), $link);
        }
        $post = [
            'ID' => $post_id, 'post_title' => $name, 'post_status' => 'draft',
            'meta_input' => [
                '_odb_linha' => $id,
                '_caracteristicas' => sanitize_textarea_field($row['Características'] ?? ''),
                '_vitrine_ofertas' => [[$store, $link]],
                '_vitrine_videos' => $source ? [[$creator, $source]] : [],
            ],
        ];
        if (!$post_id) {
            $post['post_name'] = $slug;
            $description = sanitize_textarea_field($row['Descrição'] ?? '');
            $post['post_content'] = $description ? '<!-- wp:paragraph --><p>'.nl2br(esc_html($description), false).'</p><!-- /wp:paragraph -->' : '';
        }
        $category = sanitize_text_field($row['Categoria'] ?? '');
        if ($category) {
            $term = term_exists($category, 'category') ?: wp_insert_term($category, 'category');
            if (is_wp_error($term)) return $review('Confira a categoria.');
            $post['post_category'] = [(int) $term['term_id']];
        }
        $saved = $post_id ? wp_update_post(wp_slash($post), true) : wp_insert_post(wp_slash($post), true);
        if (is_wp_error($saved)) return $saved;
        return [
            'ok' => true,
            'id' => $saved,
            'url' => admin_url('post.php?post='.$saved.'&action=edit'),
            'message' => $post_id ? 'Dados atualizados. Texto do Gutenberg preservado.' : 'Rascunho criado.',
        ];
    } finally {
        $wpdb->get_var($wpdb->prepare('SELECT RELEASE_LOCK(%s)', $lock));
    }
}
