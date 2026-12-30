<?php
defined('ABSPATH') || exit;

// A cotação pertence ao primeiro link, nunca ao título ou à busca da loja.
function odb_alvo_preco($id) {
    $oferta = vitrine_links($id,'ofertas')[0] ?? [];
    if (empty($oferta[1]) || str_contains($oferta[0], 'busca de exemplo')) return [];
    $link = $oferta[1];
    $origem = get_post_meta($id,'_odb_origem_preco',true);
    $pagina = ($origem['link'] ?? '') === $link && !empty($origem['pagina']) ? $origem['pagina'] : $link;
    return ['id'=>(int)$id, 'loja'=>$oferta[0], 'link'=>$link, 'pagina'=>$pagina,
        'chave'=>hash('sha256',wp_json_encode([$oferta,$pagina]))];
}

function odb_salvar_preco($id,$data) {
    $alvo = odb_alvo_preco($id);
    if (!$alvo || $alvo['chave'] !== ($data['chave'] ?? '') || !is_int($data['hora'] ?? null)
        || $data['hora'] > time()+30 || $data['hora'] < time()-86400) return false;
    $anterior = get_post_meta($id,'_odb_preco',true);
    if (($anterior['hora'] ?? 0) > $data['hora']) return false;
    if (!empty($data['inativo'])) return delete_post_meta($id,'_odb_preco');
    if (!is_int($data['centavos'] ?? null) || $data['centavos']<1 || $data['centavos']>999999999) return false;
    return update_post_meta($id,'_odb_preco',$data);
}

function odb_preco_html($id) {
    $alvo = odb_alvo_preco($id);
    if (!$alvo) return '';
    $p = get_post_meta($id,'_odb_preco',true);
    if (($p['chave'] ?? '') !== $alvo['chave'] || $p['hora'] <= time()-86400) {
        return '<div class="odb-consulta">Preço sob consulta na loja</div>';
    }
    $valor = number_format($p['centavos']/100,2,',','.');
    $data = wp_date('d/m H:i',$p['hora'],new DateTimeZone('America/Sao_Paulo'));
    $prefixo = !empty($p['minimo']) ? 'A partir de ' : '';
    return '<div class="odb-preco"><strong>'.$prefixo.'R$ '.$valor.'</strong><small>'.
        esc_html($alvo['loja']).' · '.esc_html($data).' BRT</small></div>';
}

add_action('init',static function(){
    register_block_type('ofertas/preco',[
        'api_version'=>3,'uses_context'=>['postId'],
        'render_callback'=>static fn($attrs,$content,$block)=>odb_preco_html($block->context['postId'] ?? get_the_ID()),
    ]);
});

add_action('add_meta_boxes_post',static function($post){
    if (!odb_alvo_preco($post->ID)) return;
    add_meta_box('odb-preco','Preço da primeira oferta',static function($post){
        $alvo = odb_alvo_preco($post->ID);
        echo odb_preco_html($post->ID);
        echo '<p><a target="_blank" rel="noreferrer" href="'.esc_url($alvo['pagina']).'">Conferir na loja</a></p>';
        wp_nonce_field('odb-preco-'.$post->ID,'odb_preco_nonce',false);
        echo '<input type="hidden" name="odb_chave" value="'.esc_attr($alvo['chave']).'">';
        echo '<label>URL original do anúncio <input type="url" class="widefat" name="odb_pagina" value="'.esc_attr($alvo['pagina']).'"></label>';
        echo '<p>Para links curtos, informe a página do mesmo anúncio. O botão mantém seu link de afiliado.</p>';
        echo '<label>Preço conferido agora (R$) <input name="odb_valor" inputmode="decimal" placeholder="Ex. 49,90"></label>';
        echo '<p>Salve para confirmar. Expira em 24 h ou quando a loja atualizar o valor. Deixe vazio para manter.</p>';
        echo '<label><input type="checkbox" name="odb_remover">Retirar o preço</label>';
    },'post','side');
});

add_action('save_post_post',static function($id){
    if (empty($_POST['odb_preco_nonce']) || !wp_verify_nonce($_POST['odb_preco_nonce'],'odb-preco-'.$id)
        || !current_user_can('edit_post',$id) || wp_is_post_autosave($id)) return;
    $alvo = odb_alvo_preco($id);
    if (!$alvo || !hash_equals($alvo['chave'],$_POST['odb_chave'] ?? '')) return;
    $pagina = esc_url_raw(wp_unslash($_POST['odb_pagina'] ?? ''),['https']);
    if ($pagina && $pagina !== $alvo['pagina']) {
        update_post_meta($id,'_odb_origem_preco',[
            'link'=>vitrine_links($id,'ofertas')[0][1], 'pagina'=>$pagina,
        ]);
        delete_post_meta($id,'_odb_preco');
        $alvo = odb_alvo_preco($id);
    }
    $valor = trim($_POST['odb_valor'] ?? '');
    if (!isset($_POST['odb_remover']) && !preg_match('/^\d{1,7}([,.]\d{1,2})?$/D',$valor)) return;
    odb_salvar_preco($id,['hora'=>time(),'chave'=>$alvo['chave'],
        'inativo'=>isset($_POST['odb_remover']),'centavos'=>(int)round((float)str_replace(',','.',$valor)*100)]);
});
