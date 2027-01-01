<?php
defined('ABSPATH') || exit;

/*
 * Um produto pendente é um rascunho com estes dados:
 *   _odb_origem    de onde veio, ex.: "Barone #1733"
 *   _odb_anuncios  [[loja, pagina, motivo]]. O primeiro sem motivo é o anúncio em uso.
 *   _odb_link      link colado, até ser conferido
 *   _odb_motivo    por que o link foi recusado
 * O link aceito vai para _vitrine_ofertas, que o tema já usa.
 */
const ODB_DOMINIOS = [
    'Mercado Livre' => ['mercadolivre.com.br', 'mercadolivre.com', 'meli.la'],
    'Shopee' => ['shopee.com.br', 'shope.ee'],
    'AliExpress' => ['aliexpress.com', 'aliexpress.us'],
];

function odb_loja_do_link($url) {
    $host = strtolower((string) wp_parse_url($url, PHP_URL_HOST));
    if (!str_starts_with($url, 'https://') || !wp_http_validate_url($url)) return '';
    foreach (ODB_DOMINIOS as $loja => $dominios) {
        foreach ($dominios as $d) if ($host === $d || str_ends_with($host, '.'.$d)) return $loja;
    }
    return '';
}

function odb_anuncios($id) {
    return array_values(array_filter((array) get_post_meta($id, '_odb_anuncios', true), 'is_array'));
}

function odb_anuncio($id) {
    foreach (odb_anuncios($id) as $a) if (empty($a[2])) return $a;
    return null;
}

function odb_pronto($id) {
    return !empty(get_post_meta($id, '_vitrine_ofertas', true)[0][1]);
}

function odb_rascunhos() {
    return get_posts(['post_type'=>'post', 'post_status'=>'draft', 'meta_key'=>'_odb_anuncios',
        'numberposts'=>-1, 'orderby'=>'ID', 'order'=>'ASC']);
}

function odb_eh_rascunho($id) {
    return $id && get_post_type($id) === 'post' && get_post_status($id) === 'draft'
        && metadata_exists('post', $id, '_odb_anuncios');
}

// O anúncio em uso saiu do ar ou foi recusado. O próximo da lista assume o lugar.
function odb_descartar_anuncio($id, $motivo) {
    $anuncios = odb_anuncios($id);
    foreach ($anuncios as &$a) {
        if (!empty($a[2])) continue;
        $a[2] = $motivo;
        break;
    }
    unset($a);
    update_post_meta($id, '_odb_anuncios', wp_slash($anuncios));
    odb_limpar_link($id);
}

function odb_limpar_link($id) {
    delete_post_meta($id, '_odb_link');
    delete_post_meta($id, '_odb_motivo');
}

function odb_link_em_uso($link, $id) {
    global $wpdb;
    return (bool) $wpdb->get_var($wpdb->prepare(
        "SELECT 1 FROM {$wpdb->postmeta} m JOIN {$wpdb->posts} p ON p.ID = m.post_id
         WHERE p.post_type = 'post' AND p.post_status <> 'trash' AND m.post_id <> %d AND
         ((m.meta_key = '_odb_link' AND m.meta_value = %s) OR (m.meta_key = '_vitrine_ofertas' AND m.meta_value LIKE %s)) LIMIT 1",
        $id, $link, '%'.$wpdb->esc_like('"'.$link.'"').'%'));
}

// Recebe o texto colado em um produto. O gerador devolve um aviso no lugar do link quando recusa o anúncio.
function odb_receber_link($id, $texto) {
    $texto = trim($texto);
    if ($texto === '') return odb_limpar_link($id);
    if (str_contains(strtolower(remove_accents($texto)), 'nao cumpre com os requisitos do programa')) {
        return odb_descartar_anuncio($id, 'Fora do programa de afiliados');
    }
    if (strtoupper($texto) === 'PAUSADO') return odb_descartar_anuncio($id, 'Anúncio pausado');
    $texto = sanitize_text_field($texto);
    $loja = odb_anuncio($id)[0] ?? '';
    $motivo = match (true) {
        odb_loja_do_link($texto) !== $loja => 'Este não é um link '.($loja === 'Mercado Livre' ? 'do ' : 'da ').$loja.'.',
        $loja === 'Mercado Livre' && !preg_match('~^https://meli\.la/[\w-]+$~D', $texto) => 'Use o link curto do gerador, que começa com https://meli.la/.',
        odb_link_em_uso($texto, $id) => 'Este link já está em outro produto.',
        default => '',
    };
    update_post_meta($id, '_odb_link', wp_slash($texto));
    update_post_meta($id, '_odb_motivo', $motivo);
}

function odb_novo_pendente($origem, $nome, $anuncios, $categoria = '') {
    $origens = (array) get_option('odb_origens', []);
    if (in_array($origem, $origens, true)) return 0;
    $id = wp_insert_post(wp_slash([
        'post_title'=>sanitize_text_field($nome), 'post_status'=>'draft', 'post_author'=>(int) get_option('odb_import_user'),
        'meta_input'=>['_odb_origem'=>$origem, '_odb_anuncios'=>$anuncios],
    ]), true);
    if (is_wp_error($id)) return $id;
    if ($categoria && ($termo = term_exists($categoria, 'category') ?: wp_insert_term($categoria, 'category')) && !is_wp_error($termo)) {
        wp_set_post_categories($id, [(int) $termo['term_id']]);
    }
    if (function_exists('odb_auto_categorizar')) odb_auto_categorizar($id, $nome);
    // A lista guarda também o que foi excluído, para o mesmo item não voltar.
    $origens[] = $origem;
    update_option('odb_origens', $origens, false);
    return $id;
}
