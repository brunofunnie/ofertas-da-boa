(() => {
    const caixa = document.getElementById('odb-faixas');
    const modelo = document.getElementById('odb-faixa-modelo');
    const adicionar = document.getElementById('odb-adicionar-faixa');
    if (!caixa || !modelo) return;

    function atualizar(linha) {
        const campo = nome => linha.querySelector(`[name^="${nome}"]`);
        const cor = campo('faixa_cor')?.value || '#b52518';
        const selo = linha.querySelector('.odb-faixa-preview .selo');
        if (!selo) return;
        selo.style.background = cor;
        selo.style.color = '#ffffff';
        selo.querySelector('.selo-nome').textContent = campo('faixa_nome')?.value.trim() || 'Seu selo';
        selo.querySelector('.selo-icone').textContent = campo('faixa_icone')?.value.trim() || '';
    }

    caixa.addEventListener('input', event => {
        const linha = event.target.closest('.odb-faixa');
        if (linha) atualizar(linha);
    });
    caixa.addEventListener('click', event => {
        const remover = event.target.closest('.odb-remover-faixa');
        if (!remover) return;
        remover.closest('.odb-faixa').remove();
    });
    adicionar?.addEventListener('click', () => {
        const fragmento = modelo.content.cloneNode(true);
        const linha = fragmento.querySelector('.odb-faixa');
        caixa.append(fragmento);
        atualizar(linha);
        linha.querySelector('input[type=text]').focus();
    });
})();
