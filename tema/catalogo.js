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

// Foto ampliada, com as miniaturas do mesmo produto empilhadas ao lado.
let janela;

function criarJanela() {
    janela = document.createElement('dialog');
    janela.className = 'ampliada';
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
    mostrarFoto(fotos.indexOf(foto));
});
