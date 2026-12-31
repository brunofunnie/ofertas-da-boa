(() => {
    const { createElement: el } = wp.element;
    const { Button, TextControl } = wp.components;
    const { MediaUpload } = wp.blockEditor;

    function Links({ rows, update }) {
        function change(index, column, value) {
            const next = rows.map(row => [...row]);
            next[index][column] = value;
            update(next);
        }
        return el('div', {},
            ...rows.map(([label, url], i) => el('div', { key: i },
                el(TextControl, { label: 'Loja', value: label, onChange: value => change(i, 0, value) }),
                el(TextControl, { label: 'Link de afiliado', type: 'url', value: url,
                    onChange: value => change(i, 1, value),
                    help: url && !/^https?:\/\//i.test(url) ? 'Inclua https:// no início do link.' : '' }),
                el(Button, { isDestructive: true, onClick: () => update(rows.filter((_, j) => j !== i)) }, 'Remover')
            )),
            el(Button, { variant: 'secondary', onClick: () => update([...rows, ['', '']]) }, 'Adicionar loja')
        );
    }

    function Fotos({ ids, update }) {
        const fotos = wp.data.useSelect(select => ids.map(id => select('core').getMedia(id)), [ids.join()]);
        return el('div', {},
            el('p', {}, 'Aparecem no carrossel do cartão, depois da foto de capa.'),
            el('div', { style: { display: 'flex', flexWrap: 'wrap', gap: 8, marginBottom: 8 } },
                ...fotos.map((foto, i) => foto && el('img', { key: ids[i], width: 56, height: 56, alt: foto.alt_text || '',
                    style: { objectFit: 'cover', borderRadius: 8 },
                    src: foto.media_details?.sizes?.thumbnail?.source_url || foto.source_url }))),
            el(MediaUpload, { allowedTypes: ['image'], multiple: 'add', gallery: true, value: ids,
                onSelect: media => update(media.map(item => item.id)),
                render: ({ open }) => el(Button, { variant: 'secondary', onClick: open },
                    ids.length ? 'Editar fotos' : 'Adicionar fotos') }),
            ids.length > 0 && el(Button, { isDestructive: true, onClick: () => update([]) }, 'Remover todas')
        );
    }

    function ProductFields() {
        const [meta, setMeta] = wp.coreData.useEntityProp('postType', 'post', 'meta');
        if (!meta) return null;
        const set = key => value => setMeta({ ...meta, [key]: value });
        return el(wp.editor.PluginDocumentSettingPanel, {
            name: 'vitrine', title: 'Detalhes da vitrine', icon: 'tag'
        },
            el('h3', {}, 'Links de afiliado'),
            el(Links, { rows: meta._vitrine_ofertas || [], update: set('_vitrine_ofertas') }),
            el('h3', {}, 'Mais fotos'),
            el(Fotos, { ids: meta._vitrine_fotos || [], update: set('_vitrine_fotos') })
        );
    }

    wp.plugins.registerPlugin('ofertas-vitrine', { render() {
        const type = wp.data.useSelect(select => select('core/editor').getCurrentPostType(), []);
        return type === 'post' ? el(ProductFields) : null;
    } });
})();

for (const [slug, title] of Object.entries({
    explorar: 'Marca e categorias', filtros: 'Seleções por tag e ordenação', ajuda: 'Lojas e guia de compra',
    cartao: 'Cartão do produto'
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
