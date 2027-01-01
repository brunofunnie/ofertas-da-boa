<?php
defined('ABSPATH') || exit;

// A mesma tabela de Todos os produtos, com uma aba para cada situação.
class Odb_Lista extends WP_List_Table {
    public string $aba = '';
    private array $abas = [];

    public function __construct() {
        parent::__construct(['singular'=>'produto', 'plural'=>'produtos', 'ajax'=>false, 'screen'=>get_current_screen()]);
        $this->abas = array_fill_keys(['prontos', ...array_keys(ODB_DOMINIOS), 'sem'], []);
        foreach (odb_rascunhos() as $p) {
            $this->abas[odb_pronto($p->ID) ? 'prontos' : (odb_anuncio($p->ID)[0] ?? 'sem')][] = $p;
        }
        $pedida = wp_unslash($_GET['aba'] ?? '');
        $cheias = array_keys(array_filter($this->abas));
        $this->aba = is_string($pedida) && !empty($this->abas[$pedida]) ? $pedida : ($cheias[0] ?? 'prontos');
    }

    private function nome_aba($aba) {
        return ['prontos'=>'Prontos para publicar', 'sem'=>'Sem anúncio'][$aba] ?? $aba;
    }

    private function eh_loja() {
        return isset(ODB_DOMINIOS[$this->aba]);
    }

    public function dica() {
        return match (true) {
            $this->aba === 'prontos' => 'Links conferidos. Só produtos com foto podem ser publicados.',
            $this->aba === 'sem' => 'Procure outro anúncio do mesmo produto e cole o endereço da página, ou exclua o produto.',
            $this->aba === 'Mercado Livre' => 'Copie os endereços, cole no gerador com a etiqueta <strong>ofertasdaboa</strong> e use Copiar todos. Depois cole no primeiro campo: cada link vai para uma linha.',
            default => 'Copie os endereços e gere os links na sua conta de afiliado. Depois cole no primeiro campo: cada link vai para uma linha.',
        };
    }

    public function prepare_items() {
        $itens = $this->abas[$this->aba];
        $busca = trim(wp_unslash((string) ($_GET['s'] ?? '')));
        if ($busca !== '') {
            $itens = array_values(array_filter($itens, static fn($p) => odb_busca_corresponde(
                $p->post_title.' '.get_post_meta($p->ID, '_odb_origem', true).' '.odb_codigo($p->ID), $busca)));
        }
        if (($_GET['orderby'] ?? '') === 'title') {
            usort($itens, static fn($a, $b) => strcasecmp(remove_accents($a->post_title), remove_accents($b->post_title)));
            if (($_GET['order'] ?? '') === 'desc') $itens = array_reverse($itens);
        }
        $this->_column_headers = [$this->get_columns(), [], $this->get_sortable_columns(), 'title'];
        // Se a última página esvaziou, mostra a anterior.
        $pagina = min($this->get_pagenum(), max(1, (int) ceil(count($itens) / ODB_POR_PAGINA)));
        $_REQUEST['paged'] = $pagina;
        $this->set_pagination_args(['total_items'=>count($itens), 'per_page'=>ODB_POR_PAGINA]);
        $this->items = array_slice($itens, ODB_POR_PAGINA * ($pagina - 1), ODB_POR_PAGINA);
    }

    public function get_columns() {
        return ['cb'=>'<input type="checkbox">'] + ($this->aba === 'prontos' ? ['odb_foto'=>'Foto'] : []) + ['title'=>'Título', 'odb_codigo'=>'Código']
            + ($this->aba === 'sem' ? ['motivo'=>'Motivo'] : ['odb_loja'=>$this->aba === 'prontos' ? 'Link' : 'Anúncio'])
            + ['origem'=>'Origem'] + match (true) { $this->eh_loja() => ['link'=>'Seu link'], $this->aba === 'sem' => ['link'=>'Novo anúncio'], default => [] };
    }

    protected function get_sortable_columns() {
        return ['title'=>['title', false, '', 'Ordenar por título.']];
    }

    protected function get_views() {
        $views = [];
        foreach ($this->abas as $aba => $itens) {
            if (!$itens) continue;
            $views[sanitize_title($aba)] = sprintf('<a href="%s"%s>%s <span class="count">(%d)</span></a>',
                esc_url(add_query_arg('aba', rawurlencode($aba), admin_url(ODB_TELA))),
                $aba === $this->aba ? ' class="current" aria-current="page"' : '', esc_html($this->nome_aba($aba)), count($itens));
        }
        return $views;
    }

    protected function get_bulk_actions() {
        return ($this->aba === 'prontos' ? ['publicar'=>'Publicar'] : []) + ($this->eh_loja() ? ['pausado'=>'Marcar anúncio como pausado'] : [])
            + ['excluir'=>'Mover para a lixeira'];
    }

    protected function extra_tablenav($which) {
        if ($which !== 'top' || !$this->items) return;
        echo '<div class="alignleft actions">';
        if ($this->aba === 'prontos') {
            echo '<button type="submit" name="acao" value="publicar:todos" class="button button-primary"><span class="dashicons dashicons-yes-alt" aria-hidden="true"></span>Publicar todos com foto</button>';
        } elseif ($this->eh_loja()) {
            echo '<button type="submit" name="acao" value="conferir" class="button button-primary"><span class="dashicons dashicons-yes" aria-hidden="true"></span>Conferir links</button> ';
            printf('<button type="button" class="button odb-copiar" data-dica="Copia os %d endereços desta página" data-enderecos="%s"><span class="dashicons dashicons-admin-page" aria-hidden="true"></span><span class="texto">Copiar endereços</span></button> ',
                count($this->items), esc_attr(implode("\n", array_map(static fn($p) => odb_anuncio($p->ID)[1], $this->items))));
            if ($this->aba === 'Mercado Livre') echo '<a class="button" href="'.esc_url(ODB_GERADOR).'" target="_blank" rel="noreferrer"><span class="dashicons dashicons-external" aria-hidden="true"></span>Abrir gerador</a>';
        }
        echo '</div>';
    }

    public function no_items() {
        echo empty($_GET['s']) ? 'Nenhum produto pendente.' : 'Nenhum produto encontrado.';
    }

    protected function column_cb($p) {
        $id = 'cb-select-'.$p->ID;
        printf('<input id="%1$s" type="checkbox" name="produto[]" value="%2$d"><label for="%1$s"><span class="screen-reader-text">Selecionar %3$s</span></label>', $id, $p->ID, esc_html(get_the_title($p)));
    }

    protected function column_title($p) {
        echo '<strong><a class="row-title" href="'.esc_url(get_edit_post_link($p->ID)).'">'.esc_html(get_the_title($p)).'</a></strong>';
    }

    protected function column_odb_codigo($p) {
        odb_codigo_campo($p->ID);
    }

    protected function column_odb_foto($p) {
        echo get_the_post_thumbnail($p, 'thumbnail') ?: '<span class="erro">Sem foto</span>';
    }

    protected function column_odb_loja($p) {
        echo $this->aba === 'prontos' ? odb_logo(get_post_meta($p->ID, '_vitrine_ofertas', true)[0][1], 'Testar o seu link')
            : odb_logo(odb_anuncio($p->ID)[1], 'Abrir anúncio');
    }

    protected function column_origem($p) {
        echo esc_html(get_post_meta($p->ID, '_odb_origem', true) ?: '—');
    }

    protected function column_motivo($p) {
        echo esc_html(implode('. ', array_unique(array_map(static fn($a) => $a[0].': '.$a[2], odb_anuncios($p->ID)))) ?: 'Anúncio original não encontrado');
    }

    protected function column_link($p) {
        $nome = get_the_title($p);
        if ($this->aba === 'sem') {
            printf('<input type="text" name="pagina[%d]" placeholder="https://" autocomplete="off" aria-label="%s">', $p->ID, esc_attr('Endereço do anúncio de '.$nome));
            return;
        }
        $link = get_post_meta($p->ID, '_odb_link', true);
        $motivo = get_post_meta($p->ID, '_odb_motivo', true);
        printf('<input type="text" name="link[%d]" value="%s" autocomplete="off" aria-label="%s">', $p->ID, esc_attr($link), esc_attr('Link de '.$nome));
        if ($link) echo $motivo ? '<span class="erro">'.esc_html($motivo).'</span>' : '<span class="odb-conferindo">Conferindo…</span>';
    }

    protected function handle_row_actions($p, $coluna, $primaria) {
        if ($coluna !== $primaria) return '';
        $nome = get_the_title($p);
        $botao = static fn($acao, $icone, $texto) => sprintf('<button type="submit" name="acao" value="%s:%d" data-dica="%s" aria-label="%s">%s</button>',
            $acao, $p->ID, esc_attr($texto), esc_attr($texto.': '.$nome), odb_icone($icone, $texto));
        $editar = static fn($icone, $texto) => sprintf('<a href="%s" data-dica="%s" aria-label="%s">%s</a>',
            esc_url(get_edit_post_link($p->ID)), esc_attr($texto), esc_attr($texto.': '.$nome), odb_icone($icone, $texto));
        $acoes = [];
        if ($this->aba === 'prontos') {
            $acoes['publicar'] = has_post_thumbnail($p) ? $botao('publicar', 'publicar', 'Publicar') : $editar('foto', 'Adicionar foto');
            $acoes['trocar'] = $botao('trocar', 'trocar', 'Trocar link');
        } elseif ($this->aba === 'sem') {
            $acoes['guardar'] = $botao('guardar', 'guardar', 'Guardar endereço');
        } else {
            $acoes['pausado'] = $botao('pausado', 'pausado', 'Anúncio pausado');
        }
        return $this->row_actions(['edit'=>$editar('edit', 'Editar')] + $acoes + ['trash'=>$botao('excluir', 'trash', 'Mover para a lixeira')]);
    }
}
