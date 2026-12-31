<?php
defined('ABSPATH') || exit;

const ODB_TELA = 'edit.php?page=links-pendentes';
const ODB_POR_PAGINA = 25; // O gerador do Mercado Livre aceita 25 endereços por vez.
const ODB_GERADOR = 'https://www.mercadolivre.com.br/afiliados/linkbuilder#hub';

add_action('admin_menu', static function () {
    $gancho = add_submenu_page('edit.php', 'Links pendentes', 'Links pendentes', 'edit_others_posts', 'links-pendentes', 'odb_tela', 1);
    add_action('load-'.$gancho, 'odb_preparar_tela');
    add_action('admin_head-'.$gancho, static function () {
        odb_estilo(); ?>
        <style>
            .odb .column-link{width:36%}.odb .column-link input{width:100%}.odb .column-odb_loja{width:80px}.odb .erro{color:#b32d2e}
            .odb .tablenav .button:has(.dashicons){display:inline-flex;align-items:center;gap:6px}
            .odb .tablenav .dashicons{font-size:18px;width:18px;height:18px;line-height:1}
            .odb-dica{clear:both;margin:0;padding-top:10px}
            @media(max-width:782px){.odb .tablenav.top .actions{display:block}.odb .tablenav.top .actions>*{margin:0 6px 8px 0}
                .odb .wp-list-table tr:not(.no-items) td.column-link{display:block!important;padding:4px 10px 12px 50px!important}
                .odb .wp-list-table tr:not(.no-items) td.column-link::before{display:none}}
        </style><?php
    });
    add_action('admin_print_footer_scripts-'.$gancho, static fn() => wp_print_inline_script_tag(file_get_contents(__DIR__.'/tela.js')));
});

function odb_preparar_tela() {
    global $odb_lista;
    require_once ABSPATH.'wp-admin/includes/class-wp-list-table.php';
    require_once __DIR__.'/lista.php';
    $odb_lista = new Odb_Lista();
    if ($_SERVER['REQUEST_METHOD'] === 'POST') odb_executar($odb_lista);
    $odb_lista->prepare_items();
}

function odb_executar($lista) {
    check_admin_referer('bulk-produtos');
    if (!current_user_can('edit_others_posts')) wp_die('Acesso negado.', 403);
    $dados = wp_unslash($_POST);
    [$acao, $alvo] = array_pad(explode(':', (string) ($dados['acao'] ?? ''), 2), 2, 0);
    $ids = [absint($alvo)];
    if (!$acao && $lista->current_action()) {
        $acao = $lista->current_action();
        $ids = array_map('absint', (array) ($dados['produto'] ?? []));
    }
    $pode = static fn($id) => odb_eh_rascunho($id) && current_user_can('edit_post', $id);
    $total = 0;

    if ($acao === 'conferir') {
        foreach ((array) ($dados['link'] ?? []) as $id => $texto) {
            $id = absint($id);
            if (!is_string($texto) || !$pode($id) || odb_pronto($id) || !odb_anuncio($id)) continue;
            odb_receber_link($id, $texto);
            $total += trim($texto) !== '';
        }
    } elseif ($acao === 'publicar') {
        if ($alvo === 'todos') $ids = array_column(odb_rascunhos(), 'ID');
        foreach ($ids as $id) {
            if (!$pode($id) || !odb_pronto($id) || !has_post_thumbnail($id) || !current_user_can('publish_post', $id)) continue;
            $total += (int) (bool) wp_update_post(['ID'=>$id, 'post_status'=>'publish']);
        }
    } else foreach (array_filter($ids, $pode) as $id) {
        if ($acao === 'pausado' && !odb_pronto($id) && odb_anuncio($id)) {
            odb_descartar_anuncio($id, 'Anúncio pausado');
        } elseif ($acao === 'excluir' && current_user_can('delete_post', $id)) {
            if (!wp_trash_post($id)) continue;
        } elseif ($acao === 'trocar' && odb_pronto($id)) {
            $link = get_post_meta($id, '_vitrine_ofertas', true)[0][1];
            delete_post_meta($id, '_vitrine_ofertas');
            update_post_meta($id, '_odb_link', wp_slash($link));
            update_post_meta($id, '_odb_motivo', 'Troque o link ou confira de novo.');
        } elseif ($acao === 'guardar' && !odb_anuncio($id)) {
            $pagina = esc_url_raw(trim((string) ($dados['pagina'][$id] ?? '')));
            $loja = odb_loja_do_link($pagina);
            if (!$loja || str_starts_with($pagina, 'https://meli.la/')) { $acao = 'endereco'; continue; }
            update_post_meta($id, '_odb_anuncios', wp_slash([...odb_anuncios($id), [$loja, $pagina, '']]));
        } else {
            continue;
        }
        $total++;
    }
    // Volta para a mesma aba, página e busca.
    wp_safe_redirect(add_query_arg(['feito'=>$acao ?: 'nada', 'total'=>$total], wp_get_raw_referer() ?: admin_url(ODB_TELA)));
    exit;
}

function odb_tela() {
    global $odb_lista;
    $total = absint($_GET['total'] ?? 0);
    $aviso = match ($_GET['feito'] ?? '') {
        'conferir' => $total ? "$total link(s) em conferência. A página se atualiza sozinha." : 'Nenhum link colado.',
        'publicar' => $total ? "$total produto(s) no site." : 'Nada foi publicado. Confira se o produto tem link e foto.',
        'pausado' => "$total anúncio(s) marcado(s) como pausado(s).",
        'excluir' => "$total produto(s) na lixeira.",
        'trocar' => 'Produto de volta à lista de links.',
        'guardar' => 'Endereço guardado. O produto está na aba da loja.',
        'endereco' => 'Endereço não aceito. Cole a página do anúncio no Mercado Livre, na Shopee ou no AliExpress.',
        'nada' => 'Escolha uma ação.',
        default => '',
    };
    $leitura = (array) get_option('odb_barone_leitura', []);
    ?>
    <div class="wrap odb">
        <h1 class="wp-heading-inline">Links pendentes</h1>
        <hr class="wp-header-end">
        <?php if ($aviso) echo '<div class="notice notice-info is-dismissible"><p>'.esc_html($aviso).'</p></div>';
        $odb_lista->views(); ?>
        <form method="get">
            <input type="hidden" name="page" value="links-pendentes"><input type="hidden" name="aba" value="<?= esc_attr($odb_lista->aba) ?>">
            <?php $odb_lista->search_box('Pesquisar produtos', 'produto'); ?>
        </form>
        <p class="odb-dica"><?= $odb_lista->dica() ?></p>
        <form method="post" id="odb-form"><?php $odb_lista->display(); ?></form>
        <?php if ($leitura) echo '<p class="description">Última leitura do catálogo do Barone: '.esc_html(wp_date('d/m H:i', $leitura[0]).'. '.$leitura[1]).'</p>'; ?>
    </div>
    <?php
}
