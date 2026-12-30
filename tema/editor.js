(() => {
    const { createElement: el } = wp.element;
    const { Button, TextControl, TextareaControl } = wp.components;
    const titles = {
        ofertas: 'Links de afiliado',
        caracteristicas: 'Características',
        videos: 'Vídeos com crédito',
    };

    function Links({ type, rows, update }) {
        const offers = type === 'ofertas';
        function change(index, column, value) {
            const next = rows.map(row => [...row]);
            next[index][column] = value;
            update(next);
        }
        return el('div', {},
            ...rows.map(([label, url], i) => el('div', { key: i },
                el(TextControl, { label: offers ? 'Loja' : 'Autor ou canal',
                    value: label, onChange: value => change(i, 0, value) }),
                el(TextControl, { label: offers ? 'Link de afiliado' : 'Vídeo original',
                    type: 'url', value: url, onChange: value => change(i, 1, value),
                    help: url && !/^https?:\/\//i.test(url) ? 'Inclua https:// no início do link.' : '' }),
                el(Button, { isDestructive: true, onClick: () => update(rows.filter((_, j) => j !== i)) }, 'Remover')
            )),
            el(Button, { variant: 'secondary', onClick: () => update([...rows, ['', '']]) },
                offers ? 'Adicionar loja' : 'Adicionar vídeo')
        );
    }

    function ProductSettings() {
        const type = wp.data.useSelect(select => select('core/editor').getCurrentPostType(), []);
        if (type !== 'post') return null;
        return el(ProductFields);
    }

    function ProductFields() {
        const [meta, setMeta] = wp.coreData.useEntityProp('postType', 'post', 'meta');
        if (!meta) return null;
        return el(wp.editor.PluginDocumentSettingPanel, {
            name: 'vitrine', title: 'Detalhes da vitrine', icon: 'tag'
        }, ...Object.entries(titles).map(([type, title]) => {
            const key = type === 'caracteristicas' ? '_caracteristicas' : '_vitrine_' + type;
            const update = value => setMeta({ ...meta, [key]: value });
            return el('section', { key }, el('h3', {}, title),
                type === 'caracteristicas'
                    ? el(TextareaControl, { label: 'Uma por linha', value: meta[key], onChange: update })
                    : el(Links, { type, rows: meta[key] || [], update })
            );
        }));
    }
    wp.plugins.registerPlugin('ofertas-vitrine', { render: ProductSettings });

    for (const [type, title] of Object.entries(titles)) {
        wp.blocks.registerBlockType('ofertas/' + type, {
            apiVersion: 3, title, icon: 'tag', category: 'theme',
            usesContext: ['postId', 'postType'],
            supports: { html: false, color: { text: true, background: true }, spacing: { margin: true, padding: true } },
            edit({ context }) {
                const meta = wp.data.useSelect(select => {
                    if (context.postType !== 'post' || !context.postId) return {};
                    return select('core').getEditedEntityRecord('postType', 'post', context.postId)?.meta || {};
                }, [context.postId, context.postType]);
                const values = type === 'caracteristicas'
                    ? meta._caracteristicas?.split('\n')
                    : meta['_vitrine_' + type]?.map(row => row[0]);
                return el('div', wp.blockEditor.useBlockProps(),
                    el('strong', {}, title),
                    values?.length && values[0] ? values.map((value, i) => el('div', {
                        key: i, className: type === 'ofertas' ? 'partner wp-element-button' : 'spec'
                    }, type === 'ofertas' ? 'Ver oferta · ' + value + ' ↗' : value))
                        : el('p', {}, 'Preencha em Produto → Detalhes da vitrine.')
                );
            },
            save: () => null,
        });
    }
})();

for (const [slug, title] of Object.entries({
    explorar: 'Marca e categorias', filtros: 'Seleções por tag e ordenação', ajuda: 'Lojas e guia de compra'
})) {
    wp.blocks.registerBlockType('ofertas/' + slug, {
        apiVersion: 3, title, category: 'theme', icon: 'screenoptions', supports: { html: false },
        edit: () => wp.element.createElement('div', wp.blockEditor.useBlockProps(), title),
        save: () => null,
    });
}

window.odbImportarFoto = async (button, produto, indice, nonce) => {
    if (wp.data.select('core/editor').isEditedPostDirty()) {
        window.alert('Salve o rascunho antes de importar.');
        return;
    }
    button.disabled = true;
    try {
        const body = new URLSearchParams({action: 'odb_foto', produto, indice, _ajax_nonce: nonce});
        const result = await (await fetch(window.ajaxurl, {method:'POST', body})).json();
        if (!result.success) throw Error(result.data);
        window.location.reload();
    } catch (error) {
        button.disabled = false;
        window.alert(error.message);
    }
};

wp.blocks.registerBlockType('ofertas/preco', {
    apiVersion: 3, title: 'Preço da primeira oferta', category: 'theme', icon: 'tag',
    usesContext: ['postId'],
    edit: () => wp.element.createElement('div', wp.blockEditor.useBlockProps(), 'Preço e horário da consulta'),
    save: () => null,
});
