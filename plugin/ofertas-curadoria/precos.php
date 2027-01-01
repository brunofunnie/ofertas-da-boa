<?php
defined('ABSPATH') || exit;

/*
 * Selos por faixa de preço. O preço é lido dos links da loja e guardado em
 * _odb_preco (detalhes) e _odb_preco_centavos (número para filtros).
 * O preço nunca aparece no site: só o selo escolhido para a faixa.
 */
const ODB_PRECOS_OPCAO = 'odb_precos_faixas';
const ODB_PRECO_META = '_odb_preco';
const ODB_PRECO_CENTAVOS_META = '_odb_preco_centavos';
const ODB_PRECO_TENTATIVA_META = '_odb_preco_tentativa';
const ODB_PRECO_VALIDADE = 43200; // 12 horas

function odb_precos_padrao() {
    return [
        ['slug'=>'ta-barato', 'nome'=>'Tá barato', 'min'=>0, 'max'=>10000, 'cor'=>'#1f8a4c', 'icone'=>'🏷️'],
        ['slug'=>'no-precinho', 'nome'=>'No precinho', 'min'=>10000, 'max'=>20000, 'cor'=>'#d97706', 'icone'=>'💰'],
        ['slug'=>'vale-a-pena', 'nome'=>'Vale a pena', 'min'=>20000, 'max'=>50000, 'cor'=>'#7a4cc2', 'icone'=>'⭐'],
        ['slug'=>'investimento', 'nome'=>'Investimento', 'min'=>50000, 'max'=>null, 'cor'=>'#311914', 'icone'=>'💎'],
    ];
}

function odb_precos_faixas() {
    $salvas = get_option(ODB_PRECOS_OPCAO, null);
    if (is_array($salvas)) return array_values(array_filter($salvas, 'is_array'));
    return odb_precos_padrao();
}

function odb_precos_hex($cor) {
    return is_string($cor) && preg_match('/^#[0-9a-fA-F]{6}$/D', $cor) ? strtolower($cor) : '#b52518';
}

function odb_precos_luminancia($hex) {
    $canais = [];
    foreach ([1, 3, 5] as $i) {
        $c = hexdec(substr($hex, $i, 2)) / 255;
        $canais[] = $c <= 0.03928 ? $c / 12.92 : pow(($c + 0.055) / 1.055, 2.4);
    }
    return 0.2126 * $canais[0] + 0.7152 * $canais[1] + 0.0722 * $canais[2];
}

function odb_precos_cor_texto($cor) {
    return '#ffffff';
}

function odb_selo_html($faixa) {
    $cor = odb_precos_hex($faixa['cor'] ?? '');
    $texto = odb_precos_cor_texto($cor);
    $icone = trim((string) ($faixa['icone'] ?? ''));
    $nome = (string) ($faixa['nome'] ?? '');
    return sprintf(
        '<span class="selo" style="background:%s;color:%s"><span class="selo-icone" aria-hidden="true">%s</span><span class="selo-nome">%s</span></span>',
        esc_attr($cor), esc_attr($texto), esc_html($icone), esc_html($nome));
}

function odb_preco_centavos($id) {
    $preco = get_post_meta((int) $id, ODB_PRECO_META, true);
    if (is_array($preco) && !empty($preco['centavos']) && (int) $preco['centavos'] > 0) return (int) $preco['centavos'];
    $centavos = get_post_meta((int) $id, ODB_PRECO_CENTAVOS_META, true);
    return is_numeric($centavos) && (int) $centavos > 0 ? (int) $centavos : null;
}

function odb_preco_gravar($id, $centavos, $link = '', $pagina = '') {
    $id = (int) $id;
    $centavos = (int) $centavos;
    if ($id <= 0 || $centavos <= 0) return false;
    $agora = time();
    $link = (string) $link;
    $pagina = (string) $pagina;
    update_post_meta($id, ODB_PRECO_META, wp_slash([
        'centavos'=>$centavos,
        'minimo'=>false,
        'id'=>$id,
        'chave'=>hash('sha256', $link),
        'hora'=>$agora,
    ]));
    update_post_meta($id, ODB_PRECO_CENTAVOS_META, $centavos);
    delete_post_meta($id, ODB_PRECO_TENTATIVA_META);
    if ($link !== '') {
        update_post_meta($id, '_odb_origem_preco', wp_slash([
            'link'=>esc_url_raw($link),
            'pagina'=>esc_url_raw($pagina),
        ]));
    }
    return true;
}

function odb_faixa_para_preco($centavos) {
    foreach (odb_precos_faixas() as $faixa) {
        $min = max(0, (int) ($faixa['min'] ?? 0));
        $max = isset($faixa['max']) && $faixa['max'] !== null && $faixa['max'] !== '' ? (int) $faixa['max'] : null;
        if ($centavos >= $min && ($max === null || $centavos < $max)) return $faixa;
    }
    return null;
}

function odb_faixa_por_slug($slug) {
    $slug = sanitize_title((string) $slug);
    if ($slug === '') return null;
    foreach (odb_precos_faixas() as $faixa) {
        if (($faixa['slug'] ?? '') === $slug) return $faixa;
    }
    return null;
}

function odb_selo_produto($id) {
    $centavos = odb_preco_centavos($id);
    if ($centavos === null) return '';
    $faixa = odb_faixa_para_preco($centavos);
    if (!$faixa) return '';
    return '<div class="selos">'.odb_selo_html($faixa).'</div>';
}

function odb_selo_atual() {
    $slug = sanitize_title((string) get_query_var('selo'));
    $faixa = odb_faixa_por_slug($slug);
    return $faixa ? $faixa['slug'] : '';
}

add_filter('query_vars', static function ($vars) {
    $vars[] = 'selo';
    return $vars;
});

add_action('pre_get_posts', static function ($q) {
    if (is_admin() || !$q->is_main_query() || !($q->is_home() || $q->is_archive() || $q->is_search())) return;
    $slug = sanitize_title((string) $q->get('selo'));
    if ($slug === '') $slug = sanitize_title(wp_unslash((string) ($_GET['selo'] ?? '')));
    $faixa = odb_faixa_por_slug($slug);
    if (!$faixa) return;
    $min = max(0, (int) ($faixa['min'] ?? 0));
    $max = isset($faixa['max']) && $faixa['max'] !== null && $faixa['max'] !== '' ? (int) $faixa['max'] : null;
    $consulta = $max === null
        ? ['key'=>ODB_PRECO_CENTAVOS_META, 'value'=>$min, 'compare'=>'>=', 'type'=>'NUMERIC']
        : ['key'=>ODB_PRECO_CENTAVOS_META, 'value'=>[$min, $max - 1], 'compare'=>'BETWEEN', 'type'=>'NUMERIC'];
    $meta = $q->get('meta_query');
    if (!is_array($meta)) $meta = [];
    $meta[] = $consulta;
    $q->set('meta_query', $meta);
});
