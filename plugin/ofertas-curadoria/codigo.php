<?php
defined('ABSPATH') || exit;

/*
 * Código curto e fixo de cada produto, para referenciar nos anúncios.
 * O padrão é o número sequencial de cinco dígitos (00001), guardado em _odb_codigo.
 * O contador nunca volta atrás, então um número não é reaproveitado.
 */
const ODB_CODIGO_META = '_odb_codigo';
const ODB_CODIGO_OPCAO = 'odb_codigo_ultimo';
const ODB_CODIGO_VERSAO = 'odb_codigo_versao';

function odb_codigo_normalizar($texto) {
    $texto = sanitize_text_field((string) $texto);
    $texto = (string) preg_replace('/\s+/u', '', $texto);
    if ($texto === '') return '';
    if (ctype_digit($texto)) $texto = str_pad($texto, 5, '0', STR_PAD_LEFT);
    return mb_substr($texto, 0, 40);
}

function odb_codigo_lock() {
    global $wpdb;
    $wpdb->get_var("SELECT GET_LOCK('odb_codigo_sequencia', 10)");
}

function odb_codigo_unlock() {
    global $wpdb;
    $wpdb->get_var("SELECT RELEASE_LOCK('odb_codigo_sequencia')");
}

function odb_codigo_ultimo() {
    global $wpdb;
    return (int) $wpdb->get_var($wpdb->prepare(
        "SELECT option_value FROM {$wpdb->options} WHERE option_name = %s", ODB_CODIGO_OPCAO));
}

function odb_codigo_gravar_contador($numero) {
    wp_cache_delete(ODB_CODIGO_OPCAO, 'options');
    update_option(ODB_CODIGO_OPCAO, $numero, false);
}

function odb_proximo_codigo() {
    odb_codigo_lock();
    try {
        $numero = odb_codigo_ultimo() + 1;
        odb_codigo_gravar_contador($numero);
        return str_pad((string) $numero, 5, '0', STR_PAD_LEFT);
    } finally {
        odb_codigo_unlock();
    }
}

// Um código numérico escolhido à mão não pode colidir com os próximos da sequência.
function odb_codigo_avancar_contador($codigo) {
    if (!ctype_digit($codigo)) return;
    $numero = (int) $codigo;
    odb_codigo_lock();
    try {
        if ($numero > odb_codigo_ultimo()) odb_codigo_gravar_contador($numero);
    } finally {
        odb_codigo_unlock();
    }
}

function odb_codigo_em_uso($codigo, $exceto = 0) {
    global $wpdb;
    return $wpdb->get_row($wpdb->prepare(
        "SELECT p.ID, p.post_title FROM {$wpdb->postmeta} m JOIN {$wpdb->posts} p ON p.ID = m.post_id
         WHERE m.meta_key = %s AND m.post_id <> %d AND m.meta_value = %s
           AND p.post_type = 'post' AND p.post_status NOT IN ('auto-draft', 'inherit') LIMIT 1",
        ODB_CODIGO_META, (int) $exceto, $codigo));
}

function odb_codigo_atribuir($id) {
    $codigo = odb_proximo_codigo();
    update_post_meta((int) $id, ODB_CODIGO_META, wp_slash($codigo));
    return $codigo;
}

function odb_codigo($id) {
    $codigo = trim((string) get_post_meta((int) $id, ODB_CODIGO_META, true));
    if ($codigo === '' && get_post_type((int) $id) === 'post' && get_post_status((int) $id) !== 'trash') {
        $codigo = odb_codigo_atribuir($id);
    }
    return $codigo;
}

// Cria os códigos que ainda faltam, em ordem de criação, uma vez só.
function odb_codigos_garantir() {
    if (get_option(ODB_CODIGO_VERSAO) === '1') return;
    global $wpdb;
    $ids = $wpdb->get_col("SELECT ID FROM {$wpdb->posts}
        WHERE post_type = 'post' AND post_status NOT IN ('auto-draft', 'inherit', 'trash') ORDER BY ID ASC");
    foreach ($ids as $id) {
        $id = (int) $id;
        if (get_post_meta($id, ODB_CODIGO_META, true) === '') odb_codigo_atribuir($id);
    }
    update_option(ODB_CODIGO_VERSAO, '1', false);
}
add_action('admin_init', 'odb_codigos_garantir');

// Todo produto novo, inclusive os rascunhos criados pelo coletor, já nasce com código.
add_action('save_post_post', static function ($id, $post) {
    if (wp_is_post_revision($id) || wp_is_post_autosave($id)) return;
    if (in_array($post->post_status, ['auto-draft', 'inherit', 'trash'], true)) return;
    if (get_post_meta($id, ODB_CODIGO_META, true) === '') odb_codigo_atribuir($id);
}, 20, 2);

// Grava o código digitado na lista de produtos.
add_action('wp_ajax_odb_salvar_codigo', static function () {
    check_ajax_referer('odb_codigo', 'nonce');
    $id = absint($_POST['id'] ?? 0);
    if (!$id || get_post_type($id) !== 'post' || !current_user_can('edit_post', $id)) {
        wp_send_json_error(['message' => 'Você não pode editar este produto.']);
    }
    $codigo = odb_codigo_normalizar(wp_unslash($_POST['codigo'] ?? ''));
    if ($codigo === '') wp_send_json_error(['message' => 'Informe um código.']);
    if ($outro = odb_codigo_em_uso($codigo, $id)) {
        wp_send_json_error(['message' => sprintf('“%s” já é o código de “%s”. Escolha outro.', $codigo, get_the_title($outro->ID))]);
    }
    update_post_meta($id, ODB_CODIGO_META, wp_slash($codigo));
    odb_codigo_avancar_contador($codigo);
    wp_send_json_success(['codigo' => $codigo]);
});

function odb_codigo_campo($id) {
    $codigo = odb_codigo($id);
    $nome = get_the_title($id);
    printf('<span class="odb-codigo-wrap"><input type="text" class="odb-codigo" data-id="%d" data-original="%s" value="%s" maxlength="40" autocomplete="off" spellcheck="false" aria-label="%s" title="Número sequencial ou uma palavra curta, tudo junto, sem espaços"><button type="button" class="odb-codigo-copiar" data-dica="Copiar código" aria-label="%s">%s</button><span class="odb-codigo-msg" role="status" aria-live="polite"></span></span>',
        (int) $id, esc_attr($codigo), esc_attr($codigo), esc_attr('Código de '.$nome),
        esc_attr('Copiar código de '.$nome), odb_icone('copiar', 'Copiar código'));
}

function odb_busca_normalizar($texto) {
    return mb_strtolower(remove_accents((string) $texto));
}

function odb_busca_palavras($texto) {
    return array_values(array_filter(preg_split('/[^\p{L}\p{N}]+/u', odb_busca_normalizar($texto)) ?: []));
}

// Uma palavra do título ou do código parece com o termo digitado, mesmo com pequenos erros.
function odb_busca_parte_parecida($termo, $palavras) {
    $termo = odb_busca_normalizar($termo);
    $tamanho = mb_strlen($termo);
    if ($tamanho <= 2 || ctype_digit($termo)) return false;
    $limite = $tamanho <= 5 ? 1 : 2;
    foreach ($palavras as $palavra) {
        if ($palavra === $termo) return true;
        $tamanhoPalavra = mb_strlen($palavra);
        if ($tamanhoPalavra < 3 || abs($tamanhoPalavra - $tamanho) > $limite) continue;
        if ($tamanho <= 3 && mb_substr($palavra, 0, 1) !== mb_substr($termo, 0, 1)) continue;
        if (levenshtein($termo, $palavra) <= $limite) return true;
    }
    return false;
}

function odb_busca_corresponde($texto, $consulta) {
    $normal = odb_busca_normalizar($texto);
    $palavras = odb_busca_palavras($texto);
    $termos = preg_split('/\s+/u', trim(odb_busca_normalizar($consulta))) ?: [];
    $encontrou = false;
    foreach ($termos as $termo) {
        if ($termo === '') continue;
        $encontrou = true;
        if (str_contains($normal, $termo)) continue;
        if (!odb_busca_parte_parecida($termo, $palavras)) return false;
    }
    return $encontrou;
}

function odb_busca_ids_aproximados($termo) {
    static $titulos = null;
    if ($titulos === null) {
        global $wpdb;
        $titulos = [];
        $linhas = $wpdb->get_results("SELECT ID, post_title FROM {$wpdb->posts}
            WHERE post_type = 'post' AND post_status NOT IN ('auto-draft', 'inherit')");
        foreach ($linhas as $linha) {
            $linha->palavras = odb_busca_palavras($linha->post_title);
            $titulos[] = $linha;
        }
    }
    $partes = odb_busca_palavras($termo);
    if (!$partes || implode('', $partes) === '' || ctype_digit(implode('', $partes))) return [];
    $ids = [];
    foreach ($titulos as $linha) {
        $achou = true;
        foreach ($partes as $parte) {
            if (!odb_busca_parte_parecida($parte, $linha->palavras)) { $achou = false; break; }
        }
        if ($achou) $ids[] = (int) $linha->ID;
    }
    return $ids;
}

// Busca dos produtos: multipalavras, código e tolerância a pequenos erros de digitação.
add_filter('posts_search', static function ($search, $query) {
    if (!$query->is_main_query() || !$query->is_search()) return $search;
    $tipo = $query->get('post_type');
    if (!empty($tipo) && $tipo !== 'post' && $tipo !== ['post']) return $search;
    $termos = (array) ($query->query_vars['search_terms'] ?? []);
    if (!$termos) {
        $texto = trim((string) $query->get('s'));
        if ($texto === '') return $search;
        $termos = [$texto];
    }
    global $wpdb;
    $condicoes = [];
    foreach ($termos as $termo) {
        $termo = trim((string) $termo);
        if ($termo === '') continue;
        $excluir = str_starts_with($termo, '-') && mb_strlen($termo) > 1;
        if ($excluir) $termo = substr($termo, 1);
        $like = '%'.$wpdb->esc_like($termo).'%';
        $partes = [
            $wpdb->prepare("{$wpdb->posts}.post_title LIKE %s", $like),
            $wpdb->prepare("{$wpdb->posts}.post_excerpt LIKE %s", $like),
            $wpdb->prepare("{$wpdb->posts}.post_content LIKE %s", $like),
            $wpdb->prepare(
                "EXISTS (SELECT 1 FROM {$wpdb->postmeta} odb_codigo WHERE odb_codigo.post_id = {$wpdb->posts}.ID
                 AND odb_codigo.meta_key = %s AND odb_codigo.meta_value LIKE %s)",
                ODB_CODIGO_META, $like),
        ];
        $compacto = (string) preg_replace('/\s+/u', '', $termo);
        if ($compacto !== '' && $compacto !== $termo) {
            $partes[] = $wpdb->prepare(
                "EXISTS (SELECT 1 FROM {$wpdb->postmeta} odb_codigo WHERE odb_codigo.post_id = {$wpdb->posts}.ID
                 AND odb_codigo.meta_key = %s AND odb_codigo.meta_value LIKE %s)",
                ODB_CODIGO_META, '%'.$wpdb->esc_like($compacto).'%');
        }
        if (!$excluir) {
            $ids = odb_busca_ids_aproximados($termo);
            if ($ids) $partes[] = "{$wpdb->posts}.ID IN (".implode(',', $ids).")";
        }
        $condicao = '('.implode(' OR ', $partes).')';
        $condicoes[] = $excluir ? 'NOT '.$condicao : $condicao;
    }
    if (!$condicoes) return $search;
    $senha = str_contains($search, "post_password = ''") ? " AND ({$wpdb->posts}.post_password = '') " : '';
    return ' AND ('.implode(' AND ', $condicoes).') '.$senha;
}, 10, 2);

function odb_codigo_scripts() {
    $s = get_current_screen();
    if (!$s || !in_array($s->id, ['edit-post', 'posts_page_links-pendentes'], true)) return;
    wp_register_script('odb-codigo', false, [], null, true);
    wp_enqueue_script('odb-codigo');
    wp_add_inline_script('odb-codigo', 'const odbCodigo='.wp_json_encode([
        'url' => admin_url('admin-ajax.php'),
        'nonce' => wp_create_nonce('odb_codigo'),
    ]).';', 'before');
    wp_add_inline_script('odb-codigo', file_get_contents(__DIR__.'/codigo.js'));
}
add_action('admin_enqueue_scripts', 'odb_codigo_scripts');
