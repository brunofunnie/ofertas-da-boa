<?php
/**
 * Plugin Name: Ofertas da Boa • Resend
 * Description: Envia os e-mails do WordPress pelo SMTP do Resend.
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('phpmailer_init', static function ($mailer) {
    $api_key = trim((string) getenv('RESEND_API_KEY'));
    $from_email = trim((string) getenv('RESEND_FROM_EMAIL'));

    if ($api_key === '' || !is_email($from_email)) {
        return;
    }

    $from_name = wp_specialchars_decode(get_option('blogname'), ENT_QUOTES);
    $mailer->setFrom($from_email, $from_name);
    $mailer->Sender = $from_email;
    $mailer->isSMTP();
    $mailer->Host = 'smtp.resend.com';
    $mailer->Port = 465;
    $mailer->SMTPSecure = $mailer::ENCRYPTION_SMTPS;
    $mailer->SMTPAuth = true;
    $mailer->Username = 'resend';
    $mailer->Password = $api_key;
    $mailer->SMTPDebug = 0;
});
