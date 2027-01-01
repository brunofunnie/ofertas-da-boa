<?php
/**
 * Plugin Name: Ofertas da Boa • Links pendentes
 * Description: Lista os produtos que ainda precisam do seu link de afiliado, confere cada link e publica os completos.
 * Version: 1.0
 * Requires PHP: 8.1
 */
defined('ABSPATH') || exit;

require_once __DIR__.'/foto.php';
require_once __DIR__.'/pendentes.php';
require_once __DIR__.'/coleta.php';
require_once __DIR__.'/codigo.php';
require_once __DIR__.'/precos.php';
require_once __DIR__.'/classificador.php';
if (is_admin()) {
    require_once __DIR__.'/icones.php';
    require_once __DIR__.'/tela.php';
    require_once __DIR__.'/precos-admin.php';
}
