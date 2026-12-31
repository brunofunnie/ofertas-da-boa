(() => {
    const LIXEIRA = 'Se estiver no site, sai na hora. Dá para restaurar em Todos os produtos → Lixeira.';
    const textos = {
        excluir: n => ({titulo: `Mover ${n} para a lixeira?`, texto: LIXEIRA, botao: 'Mover para a lixeira', perigo: true}),
        delete: n => ({titulo: `Excluir ${n} para sempre?`, texto: 'Esta ação não pode ser desfeita.', botao: 'Excluir para sempre', perigo: true}),
        pausado: n => ({titulo: `Marcar o anúncio de ${n} como pausado?`, texto: 'Este anúncio deixa de ser usado. Se houver outra loja para o produto, ela assume o lugar.', botao: 'Marcar como pausado', perigo: true}),
        publicar: n => ({titulo: `Publicar ${n}?`, texto: 'Só vão para o site os que têm link e foto.', botao: 'Publicar'}),
        trocar: n => ({titulo: `Trocar o link de ${n}?`, texto: 'O produto volta para a lista de links e precisa ser conferido de novo.', botao: 'Trocar link'}),
        untrash: n => ({titulo: `Restaurar ${n}?`, botao: 'Restaurar'}),
    };
    textos.trash = textos.excluir;
    let liberado = null;

    // O que o clique vai fazer e com quais produtos. Sem resposta, o clique segue normal.
    function pedido(alvo) {
        if (alvo.id === 'doaction' || alvo.id === 'doaction2') {
            const lugar = alvo.id === 'doaction' ? 'top' : 'bottom';
            const acao = document.getElementById('bulk-action-selector-' + lugar)?.value;
            const n = document.querySelectorAll('#the-list .check-column input:checked').length;
            return n && textos[acao] ? textos[acao](n === 1 ? '1 produto' : `${n} produtos`) : null;
        }
        if (alvo.id === 'delete_all' || alvo.id === 'delete_all2') return textos.delete('todos os produtos da lixeira');
        if (alvo.value === 'publicar:todos') return textos.publicar('todos os produtos com foto');
        const acao = alvo.name === 'acao' ? alvo.value.split(':')[0]
            : alvo.closest('.row-actions') && ['trash', 'untrash', 'delete'].find(a => alvo.parentElement.classList.contains(a));
        const nome = alvo.closest('tr')?.querySelector('.row-title, .column-title strong')?.textContent.trim();
        return textos[acao]?.(nome ? `“${nome}”` : 'este produto');
    }

    document.addEventListener('click', async event => {
        const alvo = event.target.closest?.('button, input[type=submit], .row-actions a');
        if (!alvo || alvo.closest('dialog')) return;
        if (liberado === alvo) { liberado = null; return; }
        const p = pedido(alvo);
        if (!p) return;
        event.preventDefault();
        event.stopImmediatePropagation();
        const colados = [...document.querySelectorAll('.odb .column-link input')].some(c => c.value !== c.defaultValue);
        if (colados) p.texto = [p.texto, 'Atenção: o que você colou e ainda não enviou será perdido.'].filter(Boolean).join('\n\n');
        if (!await window.odbConfirmar(p)) return alvo.focus();
        liberado = alvo;
        alvo.click();
    }, true);
})();
