<?php
defined('ABSPATH') || exit;

/*
 * Categorização e tags automáticas para produtos novos.
 * As regras usam palavras-chave do título e podem ser ajustadas aqui.
 */
function odb_texto_simples($texto) {
    $texto = mb_strtolower(remove_accents((string) $texto));
    return trim((string) preg_replace('/\s+/u', ' ', $texto));
}

function odb_categorias_regras() {
    return [
        'Saúde e Bem-estar' => ['miofascial', 'massageador', 'travesseiro cervical', 'cervical', 'ortopedico', 'postura', 'relaxante muscular', 'massagem'],
        'Pet' => ['para pet', 'de pet', 'pet shop', 'racao para', 'coleira', 'comedouro', 'bebedouro para', 'cachorro', 'caes', 'gato', 'gatos'],
        'Brinquedos' => ['brinquedo', 'brinquedos', 'pelucia', 'pelucias', 'carrinho', 'carro', 'tanque', 'drone', 'katana', 'espada', 'arminha', 'lousa magica', 'bola magica', 'sapo', 'porco', 'giroscopio', 'aranha que anda', 'cobra come', 'foguete aspersor', 'luva com lancador', 'papai noel', 'maquina de bolhas', 'camera infantil', 'motocross infantil', 'caixa de presente', 'pegadinha', 'boneca', 'blocos de montar', 'quebra-cabeca', 'lego', 'kawasaki', 'capturador e observador', 'insetos', 'lousa', 'brinquedo de agua', 'bola que voa'],
        'Beleza' => ['clareamento', 'unha', 'unhas', 'maquiagem', 'batom', 'perfume', 'parfum', 'cabelo', 'barba', 'beleza', 'chanel', 'skin care', 'skincare', 'hidratante', 'protetor solar', 'cortador de unha'],
        'Iluminação' => ['luminaria', 'lampada', 'lanterna', 'abajur', 'pisca pisca', 'cortina pisca', 'luz led', 'painel luz', 'led', 'estrela', 'estrelas', 'galaxia', 'galaxias', 'ondas do mar', 'projecoes criativas', 'projetor de teto', 'projetor de estrelas', 'mini projetor de estrelas', 'luz', 'luminarias', 'sal e agua', 'dinheiro do gta'],
        'Cozinha' => ['misturador', 'fatiador', 'mandoline', 'panela', 'churrasqueira', 'air fryer', 'air frayer', 'abridor', 'espremedor', 'debulhador', 'temporizador', 'escalfador', 'panquequeira', 'caneca', 'mixer', 'moedor', 'descascador', 'manteiga', 'selador', 'petisco', 'hashi', 'pauzinho', 'cafe', 'chaleira', 'liquidificador', 'sanduicheira', 'micro-ondas', 'microondas', 'torradeira', 'batedeira', 'tabua', 'ralador', 'legumes', 'legume', 'laranja', 'milho', 'ovo', 'ovos'],
        'Ferramentas de Corte' => ['canivete', 'serra', 'motosserra', 'tesoura', 'broca', 'brocas', 'cortadora', 'alicate de corte'],
        'Ferramentas' => ['furadeira', 'parafuso', 'parafusos', 'catraca', 'alicate', 'trena', 'pistola de fixacao', 'soprador', 'movedor de moveis', 'suporte elevador', 'gravadora laser', 'camera sonda', 'sonda endoscopica', 'bandeja magnetica', 'chave longa', 'chave de', 'ferramenta', 'ferramentas', 'maquina de solda', 'esmerilhadeira', 'lixadeira', 'suporte elevador manual'],
        'Material Elétrico' => ['fita isolante', 'tomada', 'disjuntor', 'extensao eletrica', 'plugue'],
        'Esporte' => ['futebol', 'bola de futebol', 'arco e flecha', 'arco', 'flecha', 'scuba', 'mergulho', 'filtro de agua', 'camping', 'trilha', 'aventura', 'bicicleta', 'patinete', 'tenis', 'esporte', 'esportivo', 'academia', 'halter', 'corda de pular', 'prancha', 'surfe', 'garrafa reutilizavel'],
        'Acessórios' => ['cinto', 'capinha', 'capa', 'bolsa', 'oculos', 'pelicula', 'guarda-chuva', 'calcado', 'camiseta', 'balaclava', 'anti embacante', 'controle adaptavel', 'cabo de carregamento', 'ampliador de tela', 'relogio', 'mochila', 'carteira', 'pulseira', 'colar', 'brinco', 'capa resistente', 'suporte anti', 'limpador de oculos', 'calca', 'jaqueta', 'vestuario', 'capinha magica', 'bolsa que vira'],
        'Limpeza e Lavanderia' => ['lavadora', 'lavar', 'lava loucas', 'lava e seca', 'mop', 'aspirador', 'limpador', 'limpa', 'removedor', 'passadeira', 'passador', 'vapor', 'secadora', 'escova de banheiro', 'rolo pegajoso', 'sabao', 'desentupidor', 'extrator', 'wap', 'autolimpe', 'borracha para etiquetas', 'varal', 'papel sabao', 'limpeza', 'lavanderia', 'escova eletrica rotativa'],
        'Eletrônicos' => ['caixa de som', 'caixa som', 'bluetooth', 'projetor', 'gimbal', 'estabilizador', 'camera', 'microscopio', 'detector de cameras', 'impressora', 'cabo usb', 'receptor', 'powerbank', 'painel solar', 'bluetti', 'estacao de energia', 'bateria virtual', 'fone de ouvido', 'teclado', 'computador', 'notebook', 'tablet', 'smartphone', 'celular', 'carregador', 'microfone', 'webcam', 'monitor', 'radio', 'tv', 'smart tv', 'videogame', 'video game', 'console', 'sabala', 'audio', 'interruptor remoto'],
        'Casa' => ['umidificador', 'ventilador', 'sofa', 'colchao', 'mesa', 'ducha', 'chuveiro', 'ima de geladeira', 'porta copo', 'porta objetos', 'arvore de natal', 'dispenser', 'bomba de ar', 'suportes organizadores', 'organizador', 'trava de macaneta', 'tapete', 'toalha', 'frigideira', 'presente', 'remendo'],
    ];
}

function odb_categoria_automatica($titulo) {
    $texto = odb_texto_simples($titulo);
    foreach (odb_categorias_regras() as $categoria => $padroes) {
        foreach ($padroes as $padrao) {
            $padrao = odb_texto_simples($padrao);
            if ($padrao !== '' && preg_match('/(?<![\p{L}\p{N}])'.preg_quote($padrao, '/').'(?![\p{L}\p{N}])/u', $texto)) return $categoria;
        }
    }
    return 'Casa';
}

function odb_termo_categoria($nome) {
    $nome = sanitize_text_field($nome);
    $existe = term_exists($nome, 'category');
    if ($existe) return is_array($existe) ? (int) $existe['term_id'] : (int) $existe;
    $novo = wp_insert_term($nome, 'category');
    return is_wp_error($novo) ? 0 : (int) $novo['term_id'];
}

function odb_tag_id($nome) {
    $existe = term_exists($nome, 'post_tag');
    if ($existe) return is_array($existe) ? (int) $existe['term_id'] : (int) $existe;
    $novo = wp_insert_term($nome, 'post_tag');
    return is_wp_error($novo) ? 0 : (int) $novo['term_id'];
}

function odb_tags_automaticas($titulo, $categoria) {
    $mapa = [
        'Brinquedos' => ['Para presentear'],
        'Acessórios' => ['Para presentear'],
        'Beleza' => ['Para presentear'],
        'Eletrônicos' => ['Para presentear'],
        'Iluminação' => ['Para o dia a dia'],
        'Casa' => ['Para o dia a dia'],
        'Cozinha' => ['Para o dia a dia'],
        'Limpeza e Lavanderia' => ['Para o dia a dia'],
        'Esporte' => ['Para o dia a dia'],
        'Pet' => ['Para o dia a dia'],
        'Saúde e Bem-estar' => ['Para o dia a dia'],
        'Ferramentas' => ['Para trabalhar'],
        'Ferramentas de Corte' => ['Para trabalhar'],
        'Material Elétrico' => ['Para trabalhar'],
    ];
    $tags = $mapa[$categoria] ?? [];
    $texto = odb_texto_simples($titulo);
    if ($categoria === 'Eletrônicos' && preg_match('/teclado|mouse|monitor|notebook|impressora|estabilizador|gimbal|escritorio|trabalho|cabo|carregador|powerbank/', $texto)) {
        $tags[] = 'Para trabalhar';
    }
    if (preg_match('/presente|caneca|luminaria|projetor|relogio|perfume|pelucia|chaveiro|caixa de som|fone/', $texto)) {
        $tags[] = 'Para presentear';
    }
    return array_values(array_unique($tags));
}

function odb_auto_categorizar($id, $titulo = '', $forcar = false) {
    $id = (int) $id;
    if ($id <= 0 || get_post_type($id) !== 'post') return false;
    $titulo = $titulo !== '' ? (string) $titulo : get_the_title($id);
    if ($titulo === '') return false;
    $padrao = (int) get_option('default_category');
    $atuais = array_map('intval', wp_get_post_categories($id));
    $validas = array_values(array_filter($atuais, static fn($t) => $t !== $padrao));
    if ($forcar || !$validas) {
        $categoria = odb_categoria_automatica($titulo);
        $termo = odb_termo_categoria($categoria);
        if (!$termo) return false;
        wp_set_object_terms($id, [$termo], 'category', false);
    } else {
        $termo = term_exists($validas[0]);
        $termoObj = get_term($validas[0], 'category');
        $categoria = $termoObj && !is_wp_error($termoObj) ? $termoObj->name : '';
    }
    $tags = odb_tags_automaticas($titulo, $categoria);
    $ids = [];
    foreach ($tags as $tag) {
        $tid = odb_tag_id($tag);
        if ($tid) $ids[] = $tid;
    }
    if ($ids) {
        $existentes = wp_get_post_terms($id, 'post_tag', ['fields' => 'ids']);
        $todos = array_values(array_unique(array_merge(array_map('intval', (array) $existentes), $ids)));
        wp_set_object_terms($id, $todos, 'post_tag', false);
    }
    update_post_meta($id, '_odb_categoria_auto', $categoria);
    return true;
}

add_action('save_post_post', static function ($id, $post) {
    if (wp_is_post_revision($id) || wp_is_post_autosave($id)) return;
    if (in_array($post->post_status, ['auto-draft', 'inherit', 'trash'], true)) return;
    $padrao = (int) get_option('default_category');
    $cats = array_map('intval', wp_get_post_categories($id));
    $validas = array_values(array_filter($cats, static fn($t) => $t !== $padrao));
    if (!$validas) odb_auto_categorizar($id, $post->post_title);
}, 30, 2);
