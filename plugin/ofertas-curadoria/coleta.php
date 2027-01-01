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
    $agora = time();
    $precos = [];
    global $wpdb;
    $ids = $wpdb->get_col("SELECT DISTINCT p.ID FROM {$wpdb->posts} p
        JOIN {$wpdb->postmeta} m ON m.post_id = p.ID AND m.meta_key = '_vitrine_ofertas'
        WHERE p.post_type = 'post' AND p.post_status = 'publish' ORDER BY p.ID ASC");
    foreach ($ids as $id) {
        $id = (int) $id;
        $link = '';
        $loja = '';
        foreach ((array) get_post_meta($id, '_vitrine_ofertas', true) as $o) {
            if (!empty($o[1])) { $loja = (string) ($o[0] ?? ''); $link = (string) $o[1]; break; }
        }
        if ($link === '') continue;
        $revisao = get_post_meta($id, '_odb_revisao', true);
        $pagina = is_array($revisao) ? (string) ($revisao['anuncio'] ?? $revisao['fonte'] ?? '') : '';
        if ($pagina === '') {
            foreach ((array) get_post_meta($id, '_odb_anuncios', true) as $anuncio) {
                if (!empty($anuncio[1])) { $pagina = (string) $anuncio[1]; break; }
            }
        }
        if ($pagina === '') continue;
        $preco = get_post_meta($id, ODB_PRECO_META, true);
        $hora = is_array($preco) ? (int) ($preco['hora'] ?? 0) : 0;
        $centavos = get_post_meta($id, ODB_PRECO_CENTAVOS_META, true);
        $vencido = $hora <= 0 || ($agora - $hora) >= ODB_PRECO_VALIDADE || !is_numeric($centavos) || (int) $centavos <= 0;
        if (!$vencido) continue;
        $tentativa = (int) get_post_meta($id, ODB_PRECO_TENTATIVA_META, true);
        if ($tentativa > 0 && ($agora - $tentativa) < ODB_PRECO_VALIDADE) continue;
        $precos[] = ['id'=>$id, 'loja'=>$loja, 'pagina'=>$pagina, 'link'=>$link, 'hora'=>$hora, 'id_ordem'=>$id];
    }
    usort($precos, static function ($a, $b) {
        if ($a['hora'] !== $b['hora']) return $a['hora'] <=> $b['hora'];
        return $a['id_ordem'] <=> $b['id_ordem'];
    });
    $precos = array_slice($precos, 0, 6);
    foreach ($precos as &$p) unset($p['hora'], $p['id_ordem']);
    unset($p);
    return ['conferir'=>$fila, 'precos'=>$precos, 'barone'=>(int) get_option('odb_barone_ultimo'), 'origens'=>array_values((array) get_option('odb_origens', []))];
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
            if (isset($d['preco']) && is_numeric($d['preco']) && (int) $d['preco'] > 0) {
                odb_preco_gravar($id, (int) $d['preco'], $link, (string) ($a[1] ?? ''));
            }
            if (function_exists('odb_auto_categorizar')) odb_auto_categorizar($id);
            odb_limpar_link($id);
            return ['ok'=>true, 'foto'=>!is_wp_error($foto)];
        case 'preco':
            $id = absint($d['id'] ?? 0);
            $link = (string) ($d['link'] ?? '');
            $pagina = (string) ($d['pagina'] ?? '');
            if (!$id || get_post_type($id) !== 'post' || get_post_status($id) !== 'publish' || $link === '') return ['ok'=>false];
            $linkAtual = '';
            foreach ((array) get_post_meta($id, '_vitrine_ofertas', true) as $o) {
                if (!empty($o[1])) { $linkAtual = (string) $o[1]; break; }
            }
            if ($linkAtual !== $link) return ['ok'=>false];
            update_post_meta($id, ODB_PRECO_TENTATIVA_META, time());
            if (isset($d['preco']) && is_numeric($d['preco']) && (int) $d['preco'] > 0) {
                odb_preco_gravar($id, (int) $d['preco'], $link, $pagina);
            }
            return ['ok'=>true];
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
