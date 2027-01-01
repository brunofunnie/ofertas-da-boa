(() => {
    const avisos = new Map();

    async function salvar(campo) {
        const original = campo.dataset.original;
        if (campo.value.trim() === original) return;
        const caixa = campo.closest('.odb-codigo-wrap');
        const msg = caixa?.querySelector('.odb-codigo-msg');
        const mostrar = (texto, erro = false) => {
            if (!msg) return;
            msg.textContent = texto;
            msg.classList.toggle('erro', erro);
        };
        const dados = new FormData();
        dados.append('action', 'odb_salvar_codigo');
        dados.append('nonce', odbCodigo.nonce);
        dados.append('id', campo.dataset.id);
        dados.append('codigo', campo.value);
        mostrar('Salvando…');
        campo.disabled = true;
        try {
            const resposta = await fetch(odbCodigo.url, {method: 'POST', body: dados});
            const json = await resposta.json();
            if (!json.success) throw new Error(json.data?.message || 'Não foi possível salvar.');
            campo.value = json.data.codigo;
            campo.dataset.original = json.data.codigo;
            mostrar('Salvo');
            clearTimeout(avisos.get(campo));
            avisos.set(campo, setTimeout(() => mostrar(''), 1800));
        } catch (erro) {
            mostrar(erro.message, true);
        } finally {
            campo.disabled = false;
        }
    }

    document.addEventListener('change', event => {
        if (event.target.classList?.contains('odb-codigo')) salvar(event.target);
    });

    document.addEventListener('keydown', event => {
        if (event.key !== 'Enter' || !event.target.classList?.contains('odb-codigo')) return;
        event.preventDefault();
        event.target.blur();
    });

    document.addEventListener('click', async event => {
        const botao = event.target.closest?.('.odb-codigo-copiar');
        if (!botao) return;
        const campo = botao.closest('.odb-codigo-wrap')?.querySelector('.odb-codigo');
        if (!campo) return;
        try {
            await navigator.clipboard.writeText(campo.value);
        } catch {
            campo.select();
            document.execCommand('copy');
        }
        const msg = botao.closest('.odb-codigo-wrap')?.querySelector('.odb-codigo-msg');
        if (msg) {
            msg.classList.remove('erro');
            msg.textContent = 'Copiado';
            clearTimeout(avisos.get(campo));
            avisos.set(campo, setTimeout(() => { msg.textContent = ''; }, 1500));
        }
    });
})();
