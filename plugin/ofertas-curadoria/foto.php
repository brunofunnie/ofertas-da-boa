<?php
defined('ABSPATH') || exit;

function odb_foto_valida($url) {
    return is_string($url) && preg_match('~^https://(?:http2\.mlstatic\.com|(?:[a-z0-9-]+\.)?img\.susercontent\.com|(?:[a-z0-9-]+\.)?aliexpress-media\.com|(?:[a-z0-9-]+\.)?alicdn\.com)/[a-zA-Z0-9_@./-]+\.(?:webp|jpg|png|jpeg)(?:\?[^"\'<> ]*)?$~Di', $url);
}

// Baixa, converte e anexa a capa. Devolve o ID ou o motivo da falha.
function odb_importar_foto($id, $url) {
    if (!odb_foto_valida($url)) return new WP_Error('foto', 'Imagem inválida.');
    foreach (['file','media','image'] as $lib) require_once ABSPATH."wp-admin/includes/$lib.php";
    $key = '_odb_foto_'.md5($url);
    $media = get_post_meta($id, $key, true);
    if (!$media || !wp_attachment_is_image($media)) {
        $res = wp_safe_remote_get($url, ['redirection'=>0, 'limit_response_size'=>8000001, 'timeout'=>15, 'user-agent'=>'Mozilla/5.0']);
        $body = wp_remote_retrieve_body($res);
        $size = @getimagesizefromstring($body);
        if (wp_remote_retrieve_response_code($res) !== 200 || !$size || strlen($body) > 8000000
            || $size[0]*$size[1] > 16000000 || !in_array($size[2], [IMAGETYPE_JPEG,IMAGETYPE_PNG,IMAGETYPE_WEBP], true)) {
            return new WP_Error('foto', 'Arquivo indisponível ou inválido.');
        }
        $tmp = wp_tempnam('produto.webp');
        $img = @imagecreatefromstring($body);
        if ($img) imagepalettetotruecolor($img);
        if (!$img || !function_exists('imagewebp') || !imagewebp($img, $tmp, 86)) {
            @unlink($tmp);
            return new WP_Error('foto', 'Não foi possível converter a foto.');
        }
        $media = media_handle_sideload(['name'=>sanitize_title(get_the_title($id)).'.webp', 'tmp_name'=>$tmp], $id);
        @unlink($tmp);
        if (is_wp_error($media)) return $media;
        update_post_meta($media, '_wp_attachment_image_alt', get_the_title($id));
        update_post_meta($media, '_source_url', $url);
        update_post_meta($id, $key, $media);
    }
    set_post_thumbnail($id, $media);
    return (int) $media;
}
