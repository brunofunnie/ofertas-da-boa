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
        items[0].querySelector('a')?.focus({preventScroll:true});
        const following = doc.querySelector('.wp-block-query-pagination-next');
        if (following) next.href = following.href;
        else next.remove();
    } catch {
        location.assign(next.href);
    } finally {
        next.ariaBusy = 'false';
    }
});
