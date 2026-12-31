document.addEventListener('click', async event => {
    document.querySelectorAll('.topo details[open], .ordem[open]').forEach(menu => {
        if (!menu.contains(event.target)) menu.open = false;
    });
    const next = event.target.closest('.wp-block-query-pagination-next');
    if (!next || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const query = next.closest('.wp-block-query');
    const grid = query?.querySelector('.catalogo');
    if (!grid) return;
    event.preventDefault();
    if (next.ariaBusy === 'true') return;
    next.ariaBusy = 'true';
    try {
        const response = await fetch(next.href);
        if (!response.ok) throw Error();
        const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
        const items = doc.querySelectorAll('.catalogo > li');
        if (!items.length) throw Error();
        grid.append(...items);
        items[0].querySelector('.loja')?.focus({preventScroll:true});
        const following = doc.querySelector('.wp-block-query-pagination-next');
        if (following) next.href = following.href;
        else next.remove();
    } catch {
        location.assign(next.href);
    } finally {
        next.ariaBusy = 'false';
    }
});

// Carrossel do cartão. Gira com o mouse em cima e para quando a pessoa usa as setas.
const semMovimento = matchMedia('(prefers-reduced-motion: reduce)');
let cartaoAtivo, giro;

function passarFoto(fotos, passo) {
    const trilho = fotos.querySelector('.trilho');
    const total = trilho.children.length;
    const atual = Math.round(trilho.scrollLeft / trilho.clientWidth);
    trilho.scrollTo({
        left: (atual + passo + total) % total * trilho.clientWidth,
        behavior: semMovimento.matches ? 'auto' : 'smooth',
    });
}

function pararGiro() {
    clearInterval(giro);
    giro = null;
}

document.addEventListener('pointerover', event => {
    const cartao = event.pointerType === 'mouse' ? event.target.closest('.card') : null;
    if (cartao === cartaoAtivo) return;
    pararGiro();
    cartaoAtivo = cartao;
    const fotos = cartao?.querySelector('.fotos:has(.seta)');
    if (fotos && !semMovimento.matches) giro = setInterval(() => passarFoto(fotos, 1), 1800);
});
document.documentElement.addEventListener('pointerleave', () => {
    pararGiro();
    cartaoAtivo = null;
});
document.addEventListener('click', event => {
    const seta = event.target.closest('.seta');
    if (!seta) return;
    pararGiro();
    passarFoto(seta.closest('.fotos'), Number(seta.dataset.passo));
});
document.addEventListener('scroll', event => {
    if (!event.target.classList?.contains('trilho')) return;
    const atual = Math.round(event.target.scrollLeft / event.target.clientWidth);
    event.target.parentElement.querySelectorAll('.pontos i')
        .forEach((ponto, i) => ponto.classList.toggle('ativo', i === atual));
}, true);
