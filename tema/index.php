<?php defined('ABSPATH') || exit; ?>
<!doctype html>
<html <?php language_attributes(); ?>>
<head>
<meta charset="<?php bloginfo('charset'); ?>">
<meta name="viewport" content="width=device-width,initial-scale=1">
<?php wp_head(); ?>
</head>
<body <?php body_class(); ?>>
<?php wp_body_open(); ?>
<header class="top"><div class="wrap">
    <a class="brand" href="<?= esc_url(home_url('/')) ?>"><b>%</b> Ofertas da Boa</a>
    <form action="<?= esc_url(home_url('/')) ?>" role="search">
        <input type="search" name="s" placeholder="Buscar produtos" aria-label="Buscar produtos" value="<?php echo get_search_query(); ?>">
        <button aria-label="Pesquisar"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg></button>
    </form>
</div></header>
<main class="wrap">
<nav aria-label="Categorias">
    <a class="<?= is_home() ? 'selected' : '' ?>" href="<?= esc_url(home_url('/')) ?>">Todos</a>
    <?php foreach (get_categories() as $cat): ?>
        <a class="<?= is_category($cat->term_id) ? 'selected' : '' ?>" href="<?= esc_url(get_category_link($cat)) ?>"><?= esc_html($cat->name) ?></a>
    <?php endforeach; ?>
</nav>
<?php if (is_singular() && have_posts()): the_post(); ?>
    <article>
    <div class="detail">
        <?php the_post_thumbnail('large'); ?>
        <div>
            <?php the_category(' · '); ?>
            <h1><?php the_title(); ?></h1>
            <?php if (has_excerpt()) the_excerpt(); ?>
            <?php foreach (vitrine_links(get_the_ID(), 'ofertas') as [$store, $url]): ?>
                <a class="cta partner" href="<?= esc_url($url) ?>" target="_blank" rel="sponsored noopener">Ver oferta · <?= esc_html($store) ?> ↗</a>
            <?php endforeach; ?>
            <?php if (vitrine_links(get_the_ID(), 'ofertas')): ?>
                <small>Confira preço, frete e disponibilidade na loja parceira.</small>
            <?php endif; ?>
        </div>
    </div>
    <div class="body"><?php the_content(); ?>
        <?php if ($specs = get_post_meta(get_the_ID(), '_caracteristicas', true)): ?>
            <h2>Características</h2>
            <?php foreach (explode("\n", $specs) as $line): ?>
                <div class="spec"><?= esc_html($line) ?></div>
            <?php endforeach; ?>
        <?php endif; ?>
        <?php foreach (vitrine_links(get_the_ID(), 'videos') as [$author, $url]): ?>
            <h2>Vídeo de <?= esc_html($author) ?></h2>
            <?php echo $GLOBALS['wp_embed']->shortcode(['discover'=>false], $url); ?>
            <p><a href="<?= esc_url($url) ?>" target="_blank" rel="noopener">Ver na origem · <?= esc_html($author) ?> ↗</a></p>
        <?php endforeach; ?>
    </div>
    </article>
<?php else: ?>
    <?php if (is_home() && !is_paged() && get_option('sticky_posts')):
        $featured = get_posts(['post__in'=>get_option('sticky_posts'), 'numberposts'=>5]);
        if ($featured): ?>
        <section class="highlights" aria-label="Destaques">
            <?php foreach ($featured as $post): setup_postdata($post); ?>
            <article class="hero">
                <?php the_post_thumbnail('large'); ?>
                <div><strong>✦ &nbsp; EM DESTAQUE</strong>
                    <h1><?php the_title(); ?></h1>
                    <p><?= esc_html(wp_trim_words(get_the_excerpt(), 22)) ?></p>
                    <a class="cta" href="<?php the_permalink(); ?>">Conhecer produto &nbsp; →</a>
                </div>
            </article>
            <?php endforeach; wp_reset_postdata(); ?>
        </section>
        <?php endif; endif; ?>
    <h2><?php
        if (is_search()) echo 'Busca por “'.get_search_query().'”';
        elseif (is_category()) single_cat_title();
        elseif (is_404()) echo 'Página não encontrada';
        else echo 'Todos os produtos';
    ?></h2>
    <div class="grid">
    <?php if (!have_posts()): ?><p>Nenhum produto encontrado.</p><?php endif; ?>
    <?php while (have_posts()): the_post(); ?>
        <article class="card">
            <a href="<?php the_permalink(); ?>">
                <?php the_post_thumbnail('medium_large'); ?>
                <div><strong><?= esc_html(get_the_category()[0]->name ?? '') ?></strong>
                <h3><?php the_title(); ?></h3>
                <span>Ver detalhes &nbsp; →</span></div>
            </a>
        </article>
    <?php endwhile; ?>
    </div>
    <?php the_posts_pagination(['prev_text'=>'Anterior','next_text'=>'Próxima']); ?>
<?php endif; ?>
</main>
<footer class="wrap">A compra acontece na loja parceira. Podemos receber comissão pelos links de afiliado, sem custo extra para você.</footer>
<?php wp_footer(); ?>
</body></html>
