// Janela de confirmação usada no site e no painel. Cancelar já vem selecionado.
window.odbConfirmar = ({titulo, texto = '', botao, perigo = false}) => new Promise(resolve => {
    if (!document.getElementById('odb-confirmar-estilo')) {
        const estilo = document.head.appendChild(document.createElement('style'));
        estilo.id = 'odb-confirmar-estilo';
        estilo.textContent = `
            .odb-confirmar{box-sizing:border-box;width:min(440px,calc(100vw - 32px));padding:24px;border:0;border-radius:12px;background:#fff;color:#1d2327;box-shadow:0 12px 40px #0005;font-size:15px;line-height:1.5}
            .odb-confirmar::backdrop{background:#0008}
            .odb-confirmar h2{margin:0 0 8px;padding:0;font-size:19px;line-height:1.3;color:inherit;overflow-wrap:anywhere}
            .odb-confirmar p{margin:0;white-space:pre-line}
            .odb-confirmar div{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:10px;margin-top:22px}
            .odb-confirmar button{min-height:42px;padding:8px 18px;border:1px solid #8c8f94;border-radius:6px;background:#fff;color:#1d2327;font:600 14px/1.2 inherit;font-family:inherit;cursor:pointer}
            .odb-confirmar .sim{border-color:#2447c9;background:#2447c9;color:#fff}
            .odb-confirmar .sim.perigo{border-color:#b32d2e;background:#b32d2e}
            .odb-confirmar button:focus-visible{outline:3px solid #72aee6;outline-offset:2px}`;
    }
    const janela = document.createElement('dialog');
    janela.className = 'odb-confirmar';
    janela.setAttribute('aria-labelledby', 'odb-confirmar-titulo');
    const criar = (tag, conteudo, pai = janela) => {
        const e = pai.appendChild(document.createElement(tag));
        e.textContent = conteudo;
        return e;
    };
    criar('h2', titulo).id = 'odb-confirmar-titulo';
    if (texto) criar('p', texto);
    const acoes = criar('div', '');
    const nao = criar('button', 'Cancelar', acoes), sim = criar('button', botao, acoes);
    nao.type = sim.type = 'button';
    sim.className = perigo ? 'sim perigo' : 'sim';
    nao.onclick = () => janela.close();
    sim.onclick = () => janela.close('sim');
    janela.onclose = () => { janela.remove(); resolve(janela.returnValue === 'sim'); };
    document.body.append(janela);
    janela.showModal();
    nao.focus();
});
