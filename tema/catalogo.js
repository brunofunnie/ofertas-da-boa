// Rolagem infinita. O link da próxima página continua valendo sem JavaScript e quando uma carga falha.
const PROXIMA = '.wp-block-query-pagination-next';
const fimDaLista = new IntersectionObserver(entradas => {
    if (entradas.some(entrada => entrada.isIntersecting)) carregarMais(document.querySelector(PROXIMA));
}, {rootMargin:'0px 0px 1200px'});

async function carregarMais(next, peloClique = false) {
    const grid = next?.closest('.wp-block-query')?.querySelector('.catalogo');
    if (!grid || next.ariaBusy === 'true') return;
    fimDaLista.unobserve(next);
    const texto = next.textContent;
    next.ariaBusy = 'true';
    next.textContent = 'Carregando mais produtos…';
    try {
        const response = await fetch(next.href);
        if (!response.ok) throw Error();
        const doc = new DOMParser().parseFromString(await response.text(), 'text/html');
        const items = [...doc.querySelectorAll('.catalogo > li')];
        if (!items.length) throw Error();
        // Um produto publicado durante a navegação empurra os demais e repetiria cartões.
        const id = item => item.className.match(/\bpost-\d+\b/)?.[0];
        const vistos = new Set([...grid.children].map(id).filter(Boolean));
        const novos = items.filter(item => !vistos.has(id(item)));
        grid.append(...novos);
        if (peloClique) novos[0]?.querySelector('.loja')?.focus({preventScroll:true});
        const following = doc.querySelector(PROXIMA);
        if (!following) return next.remove();
        next.href = following.href;
        fimDaLista.observe(next);
    } catch {
        // Sem nova tentativa automática: a pessoa toca no link para tentar de novo.
        if (peloClique) location.assign(next.href);
    }
    next.textContent = texto;
    next.ariaBusy = 'false';
}

const primeira = document.querySelector(PROXIMA);
if (primeira) fimDaLista.observe(primeira);

document.addEventListener('click', event => {
    document.querySelectorAll('.topo details[open], .ordem[open]').forEach(menu => {
        if (!menu.contains(event.target)) menu.open = false;
    });
    const next = event.target.closest(PROXIMA);
    if (!next || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (!next.closest('.wp-block-query')?.querySelector('.catalogo')) return;
    event.preventDefault();
    carregarMais(next, true);
});

// O texto completo do campo de busca só aparece quando cabe; em telas estreitas, usa uma versão curta.
const campoBusca = document.querySelector('.topo .wp-block-search__input');
if (campoBusca) {
    const completo = campoBusca.getAttribute('placeholder') || 'Buscar produtos, categorias ou o código do anúncio';
    const opcoes = [completo, 'Produtos, categorias ou código', 'Buscar produtos ou código'];
    const contexto = document.createElement('canvas').getContext('2d');
    const ajustarBusca = () => {
        const estilo = getComputedStyle(campoBusca);
        contexto.font = `${estilo.fontWeight} ${estilo.fontSize} ${estilo.fontFamily}`;
        const espaco = campoBusca.clientWidth - parseFloat(estilo.paddingLeft) - parseFloat(estilo.paddingRight);
        campoBusca.placeholder = opcoes.find(texto => contexto.measureText(texto).width <= espaco) || opcoes[opcoes.length - 1];
    };
    ajustarBusca();
    addEventListener('resize', ajustarBusca, {passive: true});
}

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

// Foto ampliada, com as miniaturas do mesmo produto empilhadas ao lado.
let janela;

function criarJanela() {
    janela = document.createElement('dialog');
    janela.className = 'ampliada';
    janela.tabIndex = -1;
    janela.innerHTML = `<button type="button" class="fechar" aria-label="Fechar">×</button>
        <div class="miniaturas"></div>
        <div class="palco"><img alt="">
            <button type="button" class="passo" data-passo="-1" aria-label="Foto anterior">‹</button>
            <button type="button" class="passo" data-passo="1" aria-label="Próxima foto">›</button></div>
        <div class="legenda"><h2 id="ampliada-nome"></h2><div class="lojas"></div></div>`;
    janela.setAttribute('aria-labelledby', 'ampliada-nome');
    janela.addEventListener('click', event => {
        const miniatura = event.target.closest('.miniaturas button');
        const passo = event.target.closest('.passo');
        if (event.target === janela || event.target.closest('.fechar')) janela.close();
        else if (miniatura) mostrarFoto([...miniatura.parentElement.children].indexOf(miniatura));
        else if (passo) mostrarFoto(Number(janela.dataset.atual) + Number(passo.dataset.passo));
    });
    janela.addEventListener('keydown', event => {
        const passo = {ArrowLeft:-1, ArrowUp:-1, ArrowRight:1, ArrowDown:1}[event.key];
        if (!passo) return;
        event.preventDefault();
        mostrarFoto(Number(janela.dataset.atual) + passo);
    });
    document.body.append(janela);
}

function mostrarFoto(indice) {
    const miniaturas = janela.querySelector('.miniaturas').children;
    indice = (indice + miniaturas.length) % miniaturas.length;
    janela.dataset.atual = indice;
    const grande = janela.querySelector('.palco img');
    grande.src = miniaturas[indice].dataset.grande;
    grande.alt = miniaturas[indice].querySelector('img').alt;
    [...miniaturas].forEach((item, i) => item.setAttribute('aria-current', i === indice));
    miniaturas[indice].scrollIntoView({block:'nearest', inline:'nearest'});
}

document.addEventListener('click', event => {
    const foto = event.target.closest('.ampliar');
    if (!foto) return;
    pararGiro();
    if (!janela) criarJanela();
    const cartao = foto.closest('.card');
    const fotos = [...cartao.querySelectorAll('.ampliar')];
    janela.querySelector('.miniaturas').replaceChildren(...fotos.map((item, i) => {
        const botao = document.createElement('button');
        botao.type = 'button';
        botao.dataset.grande = item.dataset.grande;
        botao.setAttribute('aria-label', `Ver foto ${i + 1} de ${fotos.length}`);
        const imagem = item.querySelector('img').cloneNode();
        imagem.sizes = '80px';
        botao.append(imagem);
        return botao;
    }));
    janela.classList.toggle('unica', fotos.length < 2);
    janela.querySelector('h2').textContent = cartao.querySelector('h3').textContent;
    janela.querySelector('.lojas').replaceChildren(...[...cartao.querySelectorAll('.loja')].map(loja => loja.cloneNode(true)));
    janela.showModal();
    janela.focus({preventScroll:true});
    mostrarFoto(fotos.indexOf(foto));
});
