(() => {
    const janela = document.getElementById('odb-origem');
    if (!janela || typeof janela.showModal !== 'function') return;
    const form = janela.querySelector('.origem-form');
    const campo = janela.querySelector('#odb-origem-codigo');
    const erro = janela.querySelector('.origem-erro');
    const botao = form.querySelector('button[type=submit]');

    const origemParametros = new Set([
        'origem', 'utm_source',
        'ig', 'insta', 'instagram', 'tt', 'tiktok', 'fb', 'face', 'facebook',
        'yt', 'youtube', 'kw', 'kwai', 'pin', 'pinterest', 'x', 'tw', 'twitter', 'tg', 'wa',
    ]);

    // O acesso pela origem é único: tira o parâmetro da URL para não abrir de novo ao atualizar.
    function limparEndereco() {
        const url = new URL(location.href);
        let mudou = false;
        for (const chave of [...url.searchParams.keys()]) {
            if (origemParametros.has(chave.toLowerCase())) {
                url.searchParams.delete(chave);
                mudou = true;
            }
        }
        if (mudou) history.replaceState(history.state, '', url.pathname + url.search + url.hash);
    }

    function limparErro() {
        erro.hidden = true;
        campo.removeAttribute('aria-invalid');
    }

    function abrir() {
        if (janela.open) return;
        limparEndereco();
        janela.showModal();
        requestAnimationFrame(() => campo.focus());
    }

    janela.querySelector('.origem-fechar').addEventListener('click', () => janela.close());
    janela.querySelector('.origem-depois').addEventListener('click', () => janela.close());
    janela.addEventListener('click', event => {
        if (event.target === janela) janela.close();
    });
    campo.addEventListener('input', limparErro);
    form.addEventListener('submit', event => {
        const codigo = campo.value.replace(/\s+/g, '').trim();
        if (!codigo) {
            event.preventDefault();
            erro.hidden = false;
            campo.setAttribute('aria-invalid', 'true');
            campo.focus();
            return;
        }
        campo.value = codigo;
        botao.disabled = true;
        botao.firstChild.textContent = 'Procurando… ';
    });

    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', abrir);
    else abrir();
})();
