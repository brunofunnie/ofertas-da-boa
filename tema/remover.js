async function odbMudar(id, acao) {
    const resposta = await fetch(odbRemover.url, {method:'POST', credentials:'same-origin', body:new URLSearchParams({
        action:'odb_remover', _ajax_nonce:odbRemover.nonce, produto:id, acao,
    })});
    if (!resposta.ok || !(await resposta.json()).success) throw Error();
}

document.addEventListener('click', async event => {
    const botao = event.target.closest('.remover, .desfazer');
    if (!botao) return;
    const desfazer = botao.classList.contains('desfazer');
    const cartao = desfazer ? botao.closest('.removido').previousElementSibling : botao.closest('.card');
    if (!desfazer && !await odbConfirmar({
        titulo:`Remover “${cartao.querySelector('h3').textContent}” do site?`,
        texto:'O produto vai para a lixeira do WordPress. Dá para restaurar depois.', botao:'Remover', perigo:true,
    })) return botao.focus();
    botao.disabled = true;
    try {
        await odbMudar(botao.dataset.id, desfazer ? 'desfazer' : 'remover');
    } catch {
        botao.disabled = false;
        botao.textContent = 'Não deu certo. Tentar de novo';
        return;
    }
    if (desfazer) {
        botao.closest('.removido').remove();
        cartao.hidden = false;
        const remover = cartao.querySelector('.remover');
        remover.disabled = false;
        remover.textContent = 'Remover';
        remover.focus();
        return;
    }
    const aviso = document.createElement('div');
    aviso.className = 'removido';
    aviso.setAttribute('role', 'status');
    const nome = document.createElement('p');
    nome.textContent = `${cartao.querySelector('h3').textContent} saiu do site.`;
    const volta = document.createElement('button');
    volta.type = 'button';
    volta.className = 'desfazer';
    volta.dataset.id = botao.dataset.id;
    volta.textContent = 'Desfazer';
    aviso.append(nome, volta);
    cartao.after(aviso);
    cartao.hidden = true;
    volta.focus();
});
