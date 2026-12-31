<?php
defined('ABSPATH') || exit;

// Conversa com o coletor pela rede interna. O domínio público não expõe a REST.
add_action('rest_api_init', static function () {
    $acesso = static function ($r) {
        $hash = (string) get_option('odb_coleta_hash');
        return $hash !== '' && hash_equals($hash, hash('sha256', (string) $r->get_header('x-coleta-token')));
    };
    register_rest_route('ofertas/v1', '/coleta', [
        ['methods'=>'GET', 'permission_callback'=>$acesso, 'callback'=>'odb_coleta_fila'],
        ['methods'=>'POST', 'permission_callback'=>$acesso, 'callback'=>'odb_coleta_gravar'],
    ]);
});

function odb_coleta_fila() {
    $fila = [];
    foreach (odb_rascunhos() as $p) {
        $link = get_post_meta($p->ID, '_odb_link', true);
        $a = odb_anuncio($p->ID);
        if ($link && $a && !get_post_meta($p->ID, '_odb_motivo', true)) {
            $fila[] = ['id'=>$p->ID, 'loja'=>$a[0], 'pagina'=>$a[1], 'link'=>$link];
        }
    }
    return ['conferir'=>$fila, 'barone'=>(int) get_option('odb_barone_ultimo'), 'origens'=>array_values((array) get_option('odb_origens', []))];
}

function odb_coleta_gravar(WP_REST_Request $r) {
    $d = (array) $r->get_json_params();
    switch ($d['acao'] ?? '') {
        case 'conferido':
            $id = absint($d['id'] ?? 0);
            $link = (string) ($d['link'] ?? '');
            // O operador pode ter trocado o link durante a conferência.
            if (!odb_eh_rascunho($id) || $link === '' || get_post_meta($id, '_odb_link', true) !== $link
                || !($a = odb_anuncio($id)) || $a[1] !== ($d['pagina'] ?? '')) return ['ok'=>false];
            if (!empty($d['motivo'])) {
                update_post_meta($id, '_odb_motivo', wp_slash(sanitize_text_field($d['motivo'])));
                return ['ok'=>true];
            }
            $foto = has_post_thumbnail($id) || empty($d['foto']) ? 0 : odb_importar_foto($id, $d['foto']);
            update_post_meta($id, '_vitrine_ofertas', wp_slash([[$a[0], $link]]));
            odb_limpar_link($id);
            return ['ok'=>true, 'foto'=>!is_wp_error($foto)];
        case 'novo':
            $origem = sanitize_text_field($d['origem'] ?? '');
            $pagina = (string) ($d['pagina'] ?? '');
            if (!$origem || empty($d['nome'])) return new WP_Error('dados', 'Dados incompletos.', ['status'=>400]);
            $loja = odb_loja_do_link($pagina);
            $id = odb_novo_pendente($origem, $d['nome'], $loja ? [[$loja, esc_url_raw($pagina), '']] : []);
            return is_wp_error($id) ? $id : ['ok'=>true, 'id'=>$id];
        case 'leitura':
            if (!empty($d['ultimo'])) update_option('odb_barone_ultimo', absint($d['ultimo']), false);
            update_option('odb_barone_leitura', [time(), sanitize_text_field($d['resultado'] ?? '')], false);
            return ['ok'=>true];
    }
    return new WP_Error('acao', 'Ação desconhecida.', ['status'=>400]);
}
