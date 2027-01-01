<?php
defined('ABSPATH') || exit;

// Ícones com dica, iguais em Todos os produtos e em Links pendentes.
const ODB_ICONES = [
    'edit'=>'edit', 'inline hide-if-no-js'=>'admin-generic', 'trash'=>'trash', 'untrash'=>'undo', 'delete'=>'dismiss',
    'publicar'=>'yes-alt', 'trocar'=>'update', 'pausado'=>'controls-pause', 'foto'=>'format-image', 'guardar'=>'saved',
    'copiar'=>'admin-page',
];

function odb_icone($chave, $texto) {
    return '<span class="dashicons dashicons-'.(ODB_ICONES[$chave] ?? 'marker').'" aria-hidden="true"></span><span class="screen-reader-text">'.esc_html($texto).'</span>';
}

function odb_logo($link, $antes = 'Abrir') {
    $loja = odb_loja_do_link($link);
    $logo = ['Mercado Livre'=>'mercado-livre.svg', 'Shopee'=>'shopee.svg', 'AliExpress'=>'aliexpress.png'][$loja] ?? '';
    $dica = $antes.($loja === 'Shopee' ? ' na ' : ' no ').$loja;
    if (!$logo) return '<a href="'.esc_url($link).'" target="_blank" rel="noreferrer">Abrir</a>';
    return '<a class="odb-logo" data-dica="'.esc_attr($dica).'" aria-label="'.esc_attr($dica).'" href="'.esc_url($link).'" target="_blank" rel="noreferrer"><img alt="" src="'
        .esc_url(get_theme_file_uri('lojas/'.$logo)).'"></a>';
}

// Troca o texto das ações nativas pelo ícone. O link e o comportamento são os do WordPress.
add_filter('post_row_actions', static function ($acoes, $post) {
    if ($post->post_type !== 'post') return $acoes;
    unset($acoes['view'], $acoes['preview']); // O produto não tem página própria.
    foreach ($acoes as $chave => $html) {
        if (!isset(ODB_ICONES[$chave])) continue;
        $texto = trim(wp_strip_all_tags($html));
        $acoes[$chave] = preg_replace_callback('~^\s*<(a|button)\b([^>]*)>.*</\1>\s*$~s', static fn($m) =>
            "<$m[1]$m[2] data-dica=\"".esc_attr($texto).'">'.odb_icone($chave, $texto)."</$m[1]>", $html);
    }
    return $acoes;
}, 20, 2);

add_filter('manage_post_posts_columns', static function ($colunas) {
    $novas = [];
    foreach ($colunas as $chave => $nome) {
        if ($chave === 'title') $novas['odb_foto'] = 'Foto';
        $novas[$chave] = $nome;
        if ($chave === 'title') {
            $novas['odb_codigo'] = 'Código';
            $novas['odb_loja'] = 'Loja';
        }
    }
    return $novas;
});
add_action('manage_post_posts_custom_column', static function ($coluna, $id) {
    if ($coluna === 'odb_foto') echo get_the_post_thumbnail($id, 'thumbnail') ?: '<span aria-hidden="true">—</span><span class="screen-reader-text">Sem foto</span>';
    if ($coluna === 'odb_codigo') odb_codigo_campo($id);
    if ($coluna === 'odb_loja') foreach ((array) get_post_meta($id, '_vitrine_ofertas', true) as $o) if (!empty($o[1])) echo odb_logo($o[1]);
}, 10, 2);

// Toda ação que muda ou remove um produto pede confirmação.
function odb_confirmar() {
    wp_enqueue_script('odb-confirmar', get_theme_file_uri('confirmar.js'), [], filemtime(get_theme_file_path('confirmar.js')), true);
    wp_add_inline_script('odb-confirmar', file_get_contents(__DIR__.'/confirmar.js'));
}
add_action('admin_enqueue_scripts', static fn($tela) => in_array($tela, ['edit.php', 'posts_page_links-pendentes'], true)
    && ($tela !== 'edit.php' || get_current_screen()->post_type === 'post') && odb_confirmar());

add_action('admin_head-edit.php', static fn() => get_current_screen()->post_type === 'post' && odb_estilo());
function odb_estilo() {
    ?>
    <style>
        .wp-list-table .row-actions{position:static;font-size:0;color:transparent;display:flex;flex-wrap:wrap;gap:2px;margin:4px 0 0 -4px;padding:0}
        .wp-list-table .row-actions .dashicons{font-size:18px;width:18px;height:18px}
        .wp-list-table .row-actions :is(a,button){display:inline-flex;padding:4px;border-radius:4px;border:0;background:none;color:#646970;cursor:pointer;text-decoration:none}
        .wp-list-table .row-actions :is(a,button):is(:hover,:focus-visible){background:#e5e9f0;color:var(--wp-admin-theme-color,#2271b1)}
        .wp-list-table .row-actions :is(.trash,.delete) :is(a,button){color:#b32d2e}
        .wp-list-table .row-actions :is(.trash,.delete) :is(a,button):is(:hover,:focus-visible){background:#fcf0f1;color:#b32d2e}
        [data-dica]{position:relative}
        [data-dica]::after{content:attr(data-dica);position:absolute;bottom:calc(100% + 6px);left:50%;transform:translateX(-50%);z-index:20;
            padding:5px 9px;border-radius:4px;background:#1d2327;color:#fff;font:12px/1.4 system-ui,sans-serif;white-space:nowrap;
            opacity:0;visibility:hidden;transition:opacity .12s;pointer-events:none}
        [data-dica]:is(:hover,:focus-visible)::after{opacity:1;visibility:visible}
        .odb-logo{display:inline-flex}.odb-logo img{width:28px;height:28px;object-fit:contain}
        .column-odb_foto{width:60px}.column-odb_foto img{width:48px;height:48px;object-fit:contain;background:#fff;border-radius:4px;display:block}
        .column-odb_loja{width:70px}
        .column-odb_codigo{width:175px}
        .odb-codigo-wrap{display:flex;align-items:center;gap:4px;flex-wrap:wrap}
        .odb-codigo-wrap .odb-codigo{width:108px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;text-align:center;padding-left:4px;padding-right:4px}
        .odb-codigo-wrap .odb-codigo-copiar{display:inline-flex;align-items:center;justify-content:center;padding:4px;border:0;border-radius:4px;background:none;color:#646970;cursor:pointer}
        .odb-codigo-wrap .odb-codigo-copiar:hover,.odb-codigo-wrap .odb-codigo-copiar:focus-visible{background:#e5e9f0;color:var(--wp-admin-theme-color,#2271b1)}
        .odb-codigo-wrap .odb-codigo-copiar .dashicons{font-size:18px;width:18px;height:18px}
        .odb-codigo-msg{display:block;font-size:12px;line-height:1.3;color:#2271b1}
        .odb-codigo-msg:empty{display:none}
        .odb-codigo-msg.erro{color:#b32d2e}
        @media(max-width:782px){.wp-list-table tr td.column-odb_foto::before{display:none!important}
            .wp-list-table tr:not(.no-items) td.column-odb_codigo{display:block!important;padding:4px 10px 12px 50px!important}
            .wp-list-table tr:not(.no-items) td.column-odb_codigo::before{content:"Código";display:block;font-size:11px;line-height:1.4;color:#646970}
            .wp-list-table .row-actions .dashicons{font-size:22px;width:22px;height:22px}
            .wp-list-table .row-actions :is(a,button){padding:9px}}
    </style>
    <?php
}
