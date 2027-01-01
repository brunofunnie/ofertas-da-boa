<?php
defined('ABSPATH') || exit;

const ODB_PRECOS_TELA = 'edit.php?page=selos-preco';

add_action('admin_menu', static function () {
    $gancho = add_submenu_page('edit.php', 'Selos de preço', 'Selos de preço', 'edit_others_posts', 'selos-preco', 'odb_precos_tela', 2);
    add_action('load-'.$gancho, 'odb_precos_preparar');
    add_action('admin_head-'.$gancho, static function () { ?>
        <style>
            .odb-precos{max-width:1040px}
            .odb-precos .descricao{max-width:760px}
            .odb-precos-status{margin:14px 0 18px;padding:10px 14px;background:#fff;border:1px solid #dcdcde;border-radius:6px;font-size:13px}
            .odb-faixa{margin:0 0 14px;padding:16px 18px;background:#fff;border:1px solid #dcdcde;border-radius:10px;box-shadow:0 1px 2px #0000000d}
            .odb-faixa-preview{margin:0 0 14px;padding:12px;background:#fff4e8;border-radius:8px}
            .odb-faixa-campos{display:grid;grid-template-columns:minmax(170px,2fr) 120px 120px 76px 96px auto;gap:12px;align-items:end}
            .odb-faixa-campos label>span{display:block;margin:0 0 4px;font-size:12px;font-weight:600;color:#50575e}
            .odb-faixa-campos input[type=text],.odb-faixa-campos input[type=number]{width:100%}
            .odb-faixa-campos input[type=color]{width:100%;height:32px;padding:2px}
            .odb-remover-faixa{color:#b32d2e;padding:6px 0;margin-bottom:1px}
            .odb-remover-faixa:hover{color:#8a1f20}
            .odb-faixa-preview .selo{display:inline-flex;align-items:center;gap:5px;padding:5px 11px;border-radius:30px;font-size:13px;font-weight:750;line-height:1.1;white-space:nowrap;max-width:100%}
            .odb-faixa-preview .selo-icone:empty{display:none}
            .odb-acoes{margin:18px 0 0;display:flex;gap:10px;align-items:center}
            .odb-icone-dica{font-size:12px;color:#646970}
            @media(max-width:960px){.odb-faixa-campos{grid-template-columns:1fr 1fr}.odb-faixa-campos label:first-child{grid-column:1/-1}}
        </style>
        <?php
    });
    add_action('admin_print_footer_scripts-'.$gancho, static function () {
        wp_print_inline_script_tag(file_get_contents(__DIR__.'/precos-admin.js'));
    });
});

function odb_precos_parse_moeda($texto) {
    $texto = trim(str_replace(' ', '', (string) $texto));
    if ($texto === '') return null;
    if (str_contains($texto, ',')) $texto = str_replace('.', '', $texto);
    $texto = str_replace(',', '.', $texto);
    if (!is_numeric($texto)) return false;
    return (int) round((float) $texto * 100);
}

function odb_precos_preparar() {
    if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') return;
    if (!current_user_can('edit_others_posts')) wp_die('Acesso negado.', 403);
    check_admin_referer('odb_precos_salvar', '_odb_precos_nonce');
    $d = wp_unslash($_POST);
    $nomes = (array) ($d['faixa_nome'] ?? []);
    $mins = (array) ($d['faixa_min'] ?? []);
    $maxs = (array) ($d['faixa_max'] ?? []);
    $cores = (array) ($d['faixa_cor'] ?? []);
    $icones = (array) ($d['faixa_icone'] ?? []);
    $slugs = (array) ($d['faixa_slug'] ?? []);
    $qtd = max(count($nomes), count($mins), count($maxs), count($cores), count($icones), count($slugs));
    $linhas = [];
    $erros = [];
    $usados = [];
    for ($i = 0; $i < $qtd; $i++) {
        $nome = trim(sanitize_text_field((string) ($nomes[$i] ?? '')));
        $minRaw = (string) ($mins[$i] ?? '');
        $maxRaw = (string) ($maxs[$i] ?? '');
        if ($nome === '' && trim($minRaw) === '' && trim($maxRaw) === '') continue;
        if ($nome === '') $erros[] = 'Dê um nome para cada faixa de preço.';
        $min = odb_precos_parse_moeda($minRaw);
        $max = odb_precos_parse_moeda($maxRaw);
        if ($min === false || $min < 0) $erros[] = sprintf('“%s”: o valor mínimo não é válido.', $nome ?: 'sem nome');
        if ($max === false || $max < 0) $erros[] = sprintf('“%s”: o valor máximo não é válido.', $nome ?: 'sem nome');
        if ($min === null) $min = 0;
        if ($max === null) $max = null;
        if (!is_int($min) || $min < 0) $min = 0;
        if (!is_int($max) && $max !== null) $max = null;
        if ($max !== null && $max <= $min) {
            $erros[] = sprintf('“%s”: o valor de baixo precisa ser maior que o de cima.', $nome ?: 'sem nome');
        }
        $cor = odb_precos_hex((string) ($cores[$i] ?? ''));
        $icone = mb_substr(trim(sanitize_text_field((string) ($icones[$i] ?? ''))), 0, 12);
        $slug = sanitize_title((string) ($slugs[$i] ?? ''));
        if ($slug === '') $slug = sanitize_title($nome);
        if ($slug === '') $slug = 'faixa';
        $base = $slug;
        $n = 2;
        while (isset($usados[$slug])) $slug = $base.'-'.$n++;
        $usados[$slug] = true;
        $linhas[] = ['slug'=>$slug, 'nome'=>$nome ?: 'Sem nome', 'min'=>$min, 'max'=>$max, 'cor'=>$cor, 'icone'=>$icone];
    }
    usort($linhas, static function ($a, $b) {
        if ($a['min'] !== $b['min']) return $a['min'] <=> $b['min'];
        $ma = $a['max'] === null ? PHP_INT_MAX : $a['max'];
        $mb = $b['max'] === null ? PHP_INT_MAX : $b['max'];
        return $ma <=> $mb;
    });
    for ($i = 1; $i < count($linhas); $i++) {
        $antes = $linhas[$i - 1];
        if ($antes['max'] === null || $linhas[$i]['min'] < $antes['max']) {
            $erros[] = sprintf('“%s” se sobrepõe a “%s”. Ajuste os limites.', $linhas[$i]['nome'], $antes['nome']);
        }
    }
    if ($erros) {
        $GLOBALS['odb_precos_linhas'] = $linhas;
        $GLOBALS['odb_precos_erros'] = array_values(array_unique($erros));
        return;
    }
    update_option(ODB_PRECOS_OPCAO, $linhas, false);
    wp_safe_redirect(add_query_arg('feito', '1', admin_url(ODB_PRECOS_TELA)));
    exit;
}

function odb_precos_linha_html($faixa) {
    $preview = $faixa;
    if (trim((string) ($preview['nome'] ?? '')) === '' || $preview['nome'] === 'Sem nome') $preview['nome'] = 'Seu selo';
    $min = number_format(((int) ($faixa['min'] ?? 0)) / 100, 2, '.', '');
    if ((int) ($faixa['min'] ?? 0) === 0) $min = '';
    $max = $faixa['max'] === null ? '' : number_format(((int) $faixa['max']) / 100, 2, '.', '');
    ?>
    <div class="odb-faixa">
        <div class="odb-faixa-preview"><?= odb_selo_html($preview) ?></div>
        <div class="odb-faixa-campos">
            <label><span>Nome do selo</span><input type="text" name="faixa_nome[]" value="<?= esc_attr($faixa['nome'] === 'Sem nome' ? '' : $faixa['nome']) ?>" maxlength="40" required placeholder="Ex.: No precinho"></label>
            <label><span>De R$ (inclui)</span><input type="number" name="faixa_min[]" value="<?= esc_attr($min) ?>" min="0" step="0.01" placeholder="0"></label>
            <label><span>Abaixo de R$</span><input type="number" name="faixa_max[]" value="<?= esc_attr($max) ?>" min="0" step="0.01" placeholder="sem limite"></label>
            <label><span>Cor</span><input type="color" name="faixa_cor[]" value="<?= esc_attr(odb_precos_hex($faixa['cor'] ?? '')) ?>"></label>
            <label><span>Ícone</span><input type="text" name="faixa_icone[]" value="<?= esc_attr($faixa['icone'] ?? '') ?>" maxlength="12" list="odb-icones" placeholder="🏷️"></label>
            <input type="hidden" name="faixa_slug[]" value="<?= esc_attr($faixa['slug'] ?? '') ?>">
            <button type="button" class="button-link odb-remover-faixa">Remover</button>
        </div>
    </div>
    <?php
}

function odb_precos_tela() {
    $erros = $GLOBALS['odb_precos_erros'] ?? [];
    $linhas = $GLOBALS['odb_precos_linhas'] ?? odb_precos_faixas();
    global $wpdb;
    $publicados = (int) $wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type = 'post' AND post_status = 'publish'");
    $comPreco = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(DISTINCT p.ID) FROM {$wpdb->posts} p JOIN {$wpdb->postmeta} m ON m.post_id = p.ID
         WHERE p.post_type = 'post' AND p.post_status = 'publish' AND m.meta_key = %s AND m.meta_value > 0",
        ODB_PRECO_CENTAVOS_META));
    $modelo = ['slug'=>'', 'nome'=>'', 'min'=>0, 'max'=>null, 'cor'=>'#b52518', 'icone'=>'🏷️'];
    ?>
    <div class="wrap odb-precos">
        <h1 class="wp-heading-inline">Selos de preço</h1>
        <hr class="wp-header-end">
        <?php if (!empty($_GET['feito'])) echo '<div class="notice notice-success is-dismissible"><p>Selos salvos.</p></div>'; ?>
        <?php if ($erros): ?>
            <div class="notice notice-error"><p><strong>Não foi possível salvar:</strong></p><ul><?php foreach ($erros as $erro) echo '<li>'.esc_html($erro).'</li>'; ?></ul></div>
        <?php endif; ?>
        <p class="descricao">Defina faixas pelo preço lido dos links. O site não mostra o preço, só o selo escolhido. O valor de cima não entra na faixa: R$&nbsp;100,00 já fica na faixa seguinte.</p>
        <div class="odb-precos-status">Preços coletados em <strong><?= $comPreco ?></strong> de <strong><?= $publicados ?></strong> produtos publicados. O coletor atualiza os preços do Mercado Livre a cada 12 horas.</div>
        <form method="post" action="<?= esc_url(admin_url(ODB_PRECOS_TELA)) ?>">
            <?php wp_nonce_field('odb_precos_salvar', '_odb_precos_nonce'); ?>
            <div id="odb-faixas">
                <?php foreach ($linhas as $faixa) odb_precos_linha_html($faixa); ?>
            </div>
            <template id="odb-faixa-modelo"><?php odb_precos_linha_html($modelo); ?></template>
            <datalist id="odb-icones">
                <option value="🏷️">Etiqueta</option><option value="💰">Dinheiro</option><option value="💸">Nota</option>
                <option value="✨">Brilhos</option><option value="⭐">Estrela</option><option value="🔥">Fogo</option>
                <option value="❤️">Coração</option><option value="🎯">Alvo</option><option value="🛒">Carrinho</option>
                <option value="🎁">Presente</option><option value="👑">Coroa</option><option value="💎">Diamante</option>
                <option value="🥇">Medalha</option><option value="⚡">Raio</option><option value="✅">Certo</option>
            </datalist>
            <div class="odb-acoes">
                <button type="button" class="button" id="odb-adicionar-faixa"><span class="dashicons dashicons-plus-alt2" aria-hidden="true"></span>Adicionar faixa</button>
                <span class="odb-icone-dica">Ícone é opcional; dá para escolher um emoji ou digitar outro.</span>
            </div>
            <p class="submit"><button type="submit" class="button button-primary">Salvar selos</button></p>
        </form>
    </div>
    <?php
}
