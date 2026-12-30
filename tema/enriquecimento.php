<?php
defined('ABSPATH') || exit;

function odb_complementar($id, $row, $dados, $link) {
    if (!$id || (int)($dados['ID'] ?? 0) !== (int)$row['id']
        || (int)get_post_meta($id, '_odb_linha', true) !== (int)$row['id']
        || get_post_status($id) !== 'draft' || !current_user_can('edit_post', $id)
        || (vitrine_links($id, 'ofertas')[0][1] ?? '') !== $link
        || get_post_field('post_title', $id, 'raw') !== ($dados['Produto'] ?? '')) {
        return ['ok'=>false, 'message'=>'Confira o vínculo, título e link antes de complementar.'];
    }
    $post = ['ID'=>$id];
    if (!trim(get_post_field('post_content', $id, 'raw'))) {
        $text = sanitize_textarea_field($row['Descrição'] ?? '');
        $post['post_content'] = implode("\n\n", array_map(static fn($p) =>
            '<!-- wp:paragraph --><p>'.esc_html(trim($p)).'</p><!-- /wp:paragraph -->',
            preg_split('/\n+/', $text, -1, PREG_SPLIT_NO_EMPTY)));
    }
    if (!trim(get_post_field('post_excerpt', $id, 'raw'))) {
        $post['post_excerpt'] = sanitize_text_field($dados['Resumo'] ?? '');
    }
    if (count($post)>1) {
        $saved = wp_update_post(wp_slash($post), true);
        if (is_wp_error($saved)) return $saved;
    }
    if (!get_post_meta($id, '_caracteristicas', true)) {
        update_post_meta($id, '_caracteristicas', sanitize_textarea_field($row['Características'] ?? ''));
    }
    if (!has_tag('', $id) && !empty($dados['Tag'])) {
        $tag = term_exists(sanitize_text_field($dados['Tag']), 'post_tag');
        if ($tag) wp_set_post_tags($id, [(int)$tag['term_id']], true);
    }
    $category = sanitize_text_field($row['Categoria'] ?? '');
    if ($category && wp_get_post_categories($id) === [(int)get_option('default_category')]) {
        $term = term_exists($category,'category') ?: wp_insert_term($category,'category');
        if (!is_wp_error($term)) wp_set_post_categories($id, [(int)$term['term_id']]);
    }
    if (!empty($dados['Página'])) {
        update_post_meta($id, '_odb_origem_preco', ['link'=>$link, 'pagina'=>esc_url_raw($dados['Página'])]);
    }
    update_post_meta($id, '_odb_revisao', wp_slash([
        'fonte'=>esc_url_raw($dados['Fonte das imagens'] ?? ''),
        'anuncio'=>esc_url_raw($dados['Página'] ?? ''),
        'fotos'=>array_slice((array)($dados['Fotos para conferir'] ?? []),0,5),
        'verificar'=>sanitize_textarea_field($row['Verificar antes de aprovar'] ?? ''),
    ]));
    return ['ok'=>true,'id'=>$id,'url'=>admin_url("post.php?post=$id&action=edit"),
        'message'=>'Rascunho enriquecido. Confira as fontes e a mídia no editor antes de publicar.'];
}

add_action('wp_head', function () {
    if (is_single() && get_the_excerpt()) {
        echo '<meta name="description" content="'.esc_attr(wp_strip_all_tags(get_the_excerpt())).'">';
    }
});

function odb_foto_valida($url) {
    return is_string($url) && preg_match('~^https://(?:http2\.mlstatic\.com|down-br\.img\.susercontent\.com)/[a-zA-Z0-9_@./-]+\.(?:webp|jpg|png|jpeg)$~D', $url);
}

add_action('add_meta_boxes_post', function ($post) {
    if ($post->post_status !== 'draft' || !get_post_meta($post->ID,'_odb_revisao',true)) return;
    add_meta_box('odb-revisao','Curadoria • fontes e imagens',function ($post) {
        $dados = get_post_meta($post->ID,'_odb_revisao',true);
        echo '<p>'.nl2br(esc_html($dados['verificar'])).'</p>';
        foreach (['anuncio'=>'Anúncio selecionado','fonte'=>'Fonte das imagens'] as $key=>$label) {
            echo '<a target="_blank" rel="noreferrer" href="'.esc_url($dados[$key]).'">'.$label.'</a> &nbsp; ';
        }
        echo '<p>Confira a variante e a autorização de uso. A primeira imagem importada vira capa se o produto não tiver uma. As demais entram na galeria do produto. Salve suas alterações antes de importar.</p>';
        foreach ($dados['fotos'] as $i=>$url) {
            if (!odb_foto_valida($url)) continue;
            echo '<a href="'.esc_url($url).'" target="_blank" rel="noreferrer">Ver foto '.(1+$i).'</a> ';
            if (current_user_can('upload_files')) {
                printf('<button type="button" class="button" onclick="odbImportarFoto(this,%d,%d,%s)">Confirmo modelo e permissão de uso. Importar</button><br>',
                    $post->ID,$i,esc_attr(wp_json_encode(wp_create_nonce('odb-foto-'.$post->ID))));
            }
        }
    },'post','normal');
});

add_action('wp_ajax_odb_foto', function () {
    $id = absint($_POST['produto'] ?? 0);
    check_ajax_referer('odb-foto-'.$id);
    if (!current_user_can('upload_files') || !current_user_can('edit_post',$id)
        || get_post_status($id) !== 'draft') wp_send_json_error('Acesso negado.',403);
    $url = get_post_meta($id,'_odb_revisao',true)['fotos'][absint($_POST['indice'])] ?? '';
    if (!odb_foto_valida($url)) wp_send_json_error('Imagem inválida.');
    $key = '_odb_foto_'.md5($url);
    $media = get_post_meta($id,$key,true);
    if (!$media || !wp_attachment_is_image($media)) {
        $res = wp_safe_remote_get($url,['redirection'=>0,'limit_response_size'=>8000001,'timeout'=>15]);
        $body = wp_remote_retrieve_body($res);
        $size = @getimagesizefromstring($body);
        if (wp_remote_retrieve_response_code($res)!==200 || !$size || strlen($body)>8000000
            || $size[0]*$size[1]>16000000 || !in_array($size[2],[IMAGETYPE_JPEG,IMAGETYPE_PNG,IMAGETYPE_WEBP],true)) {
            wp_send_json_error('Arquivo indisponível ou inválido.');
        }
        $tmp = wp_tempnam('produto.webp');
        $img = @imagecreatefromstring($body);
        if (!$img || !function_exists('imagewebp') || !imagewebp($img,$tmp,86)) {
            @unlink($tmp);
            wp_send_json_error('Não foi possível converter a foto.');
        }
        $media = media_handle_sideload(['name'=>sanitize_title(get_the_title($id)).'.webp','tmp_name'=>$tmp],$id);
        @unlink($tmp);
        if (is_wp_error($media)) wp_send_json_error($media->get_error_message());
        update_post_meta($media,'_wp_attachment_image_alt',get_the_title($id));
        update_post_meta($media,'_source_url',$url);
        update_post_meta($id,$key,$media);
    }
    if (get_post_status($id) !== 'draft') wp_send_json_error('O produto saiu de rascunho.');
    if (!has_post_thumbnail($id)) {
        set_post_thumbnail($id,$media);
    } elseif ((int)get_post_thumbnail_id($id) !== (int)$media) {
        $content = get_post_field('post_content',$id,'raw');
        if (!str_contains($content, 'wp-image-'.$media.'"')) {
            $image = wp_get_attachment_image_src($media,'large');
            if (!$image) wp_send_json_error('Confira a foto na biblioteca.');
            $block = sprintf('<!-- wp:image {"id":%d,"sizeSlug":"large","linkDestination":"none"} --><figure class="wp-block-image size-large"><img src="%s" alt="%s" class="wp-image-%d"/></figure><!-- /wp:image -->',
                $media,esc_url($image[0]),esc_attr(get_the_title($id)),$media);
            $end = '</figure><!-- /wp:gallery -->';
            $marker = '<!-- wp:gallery {"linkTo":"none","className":"odb-fotos"} -->';
            if (str_contains($content,$marker) && str_ends_with($content,$end)) {
                $content = substr($content,0,-strlen($end))."\n\n".$block.$end;
            } else {
                $content .= "\n\n".$marker.'<figure class="wp-block-gallery has-nested-images columns-default is-cropped odb-fotos">'.$block.$end;
            }
            $saved = wp_update_post(wp_slash(['ID'=>$id,'post_content'=>$content]),true);
            if (is_wp_error($saved)) wp_send_json_error($saved->get_error_message());
        }
    }
    wp_send_json_success($media);
});
