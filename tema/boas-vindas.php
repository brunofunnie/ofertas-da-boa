<?php
defined('ABSPATH') || exit;

// Convite para digitar o código quando a pessoa chega com ?ig, ?tt, ?fb ou ?origem=Instagram.
function odb_origens_curtas() {
    return [
        'ig' => 'Instagram', 'insta' => 'Instagram', 'instagram' => 'Instagram',
        'tt' => 'TikTok', 'tiktok' => 'TikTok',
        'fb' => 'Facebook', 'face' => 'Facebook', 'facebook' => 'Facebook',
        'yt' => 'YouTube', 'youtube' => 'YouTube',
        'kw' => 'Kwai', 'kwai' => 'Kwai',
        'pin' => 'Pinterest', 'pinterest' => 'Pinterest',
        'x' => 'X', 'tw' => 'X', 'twitter' => 'X',
        'tg' => 'Telegram', 'wa' => 'WhatsApp',
    ];
}

function odb_origem_url() {
    foreach (['origem', 'utm_source'] as $chave) {
        $valor = $_GET[$chave] ?? '';
        if (!is_string($valor)) continue;
        $valor = trim(sanitize_text_field(wp_unslash($valor)));
        if ($valor !== '') return mb_substr($valor, 0, 24);
    }
    $curtas = odb_origens_curtas();
    foreach ($_GET as $chave => $valor) {
        $chave = strtolower((string) $chave);
        if (!isset($curtas[$chave])) continue;
        $valor = is_string($valor) ? trim(wp_unslash($valor)) : '';
        if ($valor === '' || in_array(strtolower($valor), ['1', 'sim', 'true', 'on'], true)) return $curtas[$chave];
    }
    return '';
}

add_action('wp_enqueue_scripts', static function () {
    if (odb_origem_url() === '') return;
    wp_enqueue_script('odb-boas-vindas', get_theme_file_uri('boas-vindas.js'), [], filemtime(get_theme_file_path('boas-vindas.js')), true);
});

add_action('wp_footer', static function () {
    if (is_admin() || is_feed()) return;
    $origem = odb_origem_url();
    if ($origem === '') return;
    ?>
    <dialog class="origem-convite" id="odb-origem" aria-labelledby="odb-origem-titulo">
        <button type="button" class="fechar origem-fechar" aria-label="Fechar">×</button>
        <span class="origem-selo">via <?= esc_html($origem) ?></span>
        <h2 id="odb-origem-titulo">A oferta que você viu está logo ali.</h2>
        <p class="origem-texto">Digite o código do produto que apareceu no anúncio. A gente leva você direto ao achado, sem rodeios.</p>
        <form class="origem-form" action="<?= esc_url(home_url('/')) ?>" method="get">
            <label for="odb-origem-codigo">Código do produto</label>
            <input id="odb-origem-codigo" name="s" type="text" maxlength="40" placeholder="Ex.: 00009 ou laranja12" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="go">
            <p class="origem-erro" role="alert" hidden>Digite o código que aparece no anúncio para continuar.</p>
            <button type="submit">Ver meu achado <span aria-hidden="true">→</span></button>
        </form>
        <p class="origem-dica">O código está no vídeo e no texto da postagem. Pode ter 5 dígitos ou ser uma palavra curta, tudo junto.</p>
        <button type="button" class="origem-depois">Prefiro dar uma olhada no site</button>
    </dialog>
    <?php
}, 5);
