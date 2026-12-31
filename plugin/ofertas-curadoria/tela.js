(() => {
    const campos = [...document.querySelectorAll('.odb .column-link input')];

    // Cola um link por linha, a partir do campo escolhido.
    document.addEventListener('paste', event => {
        const campo = event.target.closest?.('input[name^="link["]');
        const linhas = event.clipboardData?.getData('text').replace(/\s+$/, '').split(/\r?\n/) ?? [];
        if (!campo || linhas.length < 2) return;
        event.preventDefault();
        const destino = [...campo.closest('table').querySelectorAll('input[name^="link["]')];
        const inicio = destino.indexOf(campo);
        linhas.forEach((linha, i) => { if (destino[inicio + i]) destino[inicio + i].value = linha.trim(); });
    });

    // Enter usa o botão certo, não o primeiro do formulário.
    document.addEventListener('keydown', event => {
        const campo = event.target;
        if (event.key !== 'Enter' || !campo.matches?.('#odb-form input[type=text]')) return;
        event.preventDefault();
        if (campo.matches('.current-page')) {
            const url = new URL(location.href);
            ['feito', 'total'].forEach(p => url.searchParams.delete(p));
            url.searchParams.set('paged', campo.value);
            location.href = url;
        } else if (campo.name.startsWith('pagina[')) {
            campo.closest('tr').querySelector('button[value^="guardar:"]').click();
        } else {
            document.querySelector('button[value=conferir]').click();
        }
    });

    for (const botao of document.querySelectorAll('.odb-copiar')) {
        botao.addEventListener('click', async () => {
            const texto = botao.dataset.enderecos;
            try {
                await navigator.clipboard.writeText(texto);
            } catch {
                const area = document.body.appendChild(document.createElement('textarea'));
                area.value = texto;
                area.select();
                document.execCommand('copy');
                area.remove();
                botao.focus();
            }
            const rotulo = botao.querySelector('.texto');
            rotulo.textContent = 'Copiado';
            setTimeout(() => { rotulo.textContent = 'Copiar endereços'; }, 1500);
        });
    }

    // Avisa antes de trocar de página com links colados e ainda não enviados.
    let enviando = false;
    document.addEventListener('submit', () => { enviando = true; });
    addEventListener('beforeunload', event => {
        if (!enviando && campos.some(c => c.value !== c.defaultValue)) event.preventDefault();
    });

    // Só recarrega quando não há nada digitado para perder.
    if (document.querySelector('.odb-conferindo')) {
        setInterval(() => {
            if (!document.querySelector('dialog[open]') && campos.every(c => c.value === c.defaultValue)) {
                location.replace(location.href.replace(/&(feito|total)=[^&#]*/g, ''));
            }
        }, 6000);
    }
})();
