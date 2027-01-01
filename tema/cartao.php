<?php
defined('ABSPATH') || exit;

// Cada produto é um cartão com fotos, nome e o link direto para a loja.
const ODB_LOJAS = [
    'mercado-livre.svg' => ['no Mercado Livre', ['mercadolivre.com.br','mercadolivre.com','meli.la']],
    'shopee.svg' => ['na Shopee', ['shopee.com.br','shope.ee']],
    'aliexpress.png' => ['no AliExpress', ['aliexpress.com','aliexpress.us']],
];

function odb_loja($nome, $link) {
    $host = strtolower((string) wp_parse_url($link, PHP_URL_HOST));
    foreach (ODB_LOJAS as $logo => [$texto, $dominios]) {
        foreach ($dominios as $dominio) {
            if ($host === $dominio || str_ends_with($host, '.'.$dominio)) return [$logo, $texto];
        }
    }
    return ['', 'em '.$nome];
}

function odb_fotos($id) {
    $fotos = array_merge([get_post_thumbnail_id($id)], (array) get_post_meta($id, '_vitrine_fotos', true));
    return array_values(array_filter(array_unique(array_map('absint', $fotos)), 'wp_attachment_is_image'));
}

function odb_cartao($id) {
    if (!$id) return '';
    $titulo = get_the_title($id);
    $ofertas = array_values(array_filter(vitrine_links($id, 'ofertas'),
        static fn($o) => !empty($o[0]) && preg_match('~^https?://~i', $o[1] ?? '')));
    $abre = $ofertas ? 'target="_blank" rel="sponsored noopener" href="'.esc_url($ofertas[0][1]).'"' : '';
    $fotos = odb_fotos($id);
    $html = '<div class="card"><div class="fotos">';
    if ($fotos) {
        $html .= '<div class="trilho">';
        foreach ($fotos as $i => $foto) {
            $html .= '<button type="button" class="ampliar" aria-haspopup="dialog" data-grande="'.
                esc_url(wp_get_attachment_image_url($foto, 'full')).'" aria-label="'.
                esc_attr("Ampliar foto de $titulo").'"'.($i ? ' tabindex="-1"' : '').'>'.wp_get_attachment_image($foto, 'medium_large', false, [
                'alt' => $i ? $titulo.', foto '.($i+1) : $titulo, 'draggable' => 'false', 'loading' => 'lazy',
                'sizes' => '(max-width:369px) 100vw, (max-width:1150px) 50vw, 33vw',
            ]).'</button>';
        }
        $html .= '</div>';
    }
    if (count($fotos) > 1) {
        $html .= '<button type="button" class="seta" data-passo="-1" aria-label="Foto anterior">‹</button>'.
            '<button type="button" class="seta" data-passo="1" aria-label="Próxima foto">›</button>'.
            '<span class="pontos" aria-hidden="true">'.str_repeat('<i></i>', count($fotos)).'</span>';
    }
    if (str_contains($ofertas[0][0] ?? '', 'busca de exemplo')) $html .= '<span class="demo">Exemplo</span>';
    $html .= odb_botao_remover($id).'</div><h3>'.($abre ? "<a $abre>".esc_html($titulo).'</a>' : esc_html($titulo)).'</h3>';
    if (function_exists('odb_selo_produto')) $html .= odb_selo_produto($id);
    foreach ($ofertas as [$nome, $link]) {
        [$logo, $texto] = odb_loja($nome, $link);
        $html .= '<a class="loja" target="_blank" rel="sponsored noopener" href="'.esc_url($link).
            '" aria-label="'.esc_attr("Ver $texto: $titulo (abre em nova aba)").'">'.
            ($logo ? '<img src="'.esc_url(get_theme_file_uri("lojas/$logo")).'" alt="" width="32" height="32">' : '').
            '<span>Ver '.esc_html($texto).'</span></a>';
    }
    return $html.'</div>';
}

add_action('init', static function () {
    register_post_meta('post', '_vitrine_fotos', [
        'type' => 'array', 'single' => true, 'default' => [],
        'show_in_rest' => ['schema' => ['type'=>'array', 'items'=>['type'=>'integer']]],
        'auth_callback' => static fn($allowed, $meta, $id) => current_user_can('edit_post', $id),
    ]);
    register_block_type('ofertas/cartao', [
        'api_version' => 3, 'uses_context' => ['postId'], 'supports' => ['html'=>false],
        'render_callback' => static fn($attrs, $content, $block) => odb_cartao($block->context['postId'] ?? get_the_ID()),
    ]);
});

// Não há página de detalhes. A prévia no editor mostra o cartão.
add_action('template_redirect', static function () {
    if (is_singular('post') && !is_preview()) {
        wp_safe_redirect(home_url('/'));
        exit;
    }
});
