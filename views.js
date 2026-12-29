const esc = (s = '') => String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const categories = all => [...new Set(all.map(p => p.category))].sort((a,b) => a.localeCompare(b,'pt-BR'))
const logo = '<a class="logo" href="/"><b>%</b>Ofertas da Boa</a>'
const icons = {
  search: '<circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/>',
  heart: '<path d="M12 21 3 12C-3 4 7-1 12 6 17-1 27 4 21 12Z"/>',
  arrow: '<path d="M3 12h18m-7-7 7 7-7 7"/>',
  next: '<path d="m9 5 7 7-7 7"/>',
  back: '<path d="m15 5-7 7 7 7"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>'
}
const icon = key => `<svg aria-hidden="true" viewBox="0 0 24 24">${icons[key]}</svg>`
export function page(title, body, q = '', panel = false) {
  return `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
  <title>${esc(title)} · Ofertas da Boa</title><link rel="stylesheet" href="/public/style.css"><script defer src="/public/app.js"></script>
  <header><div class="wrap bar">${logo}${panel ? '<a href="/admin">Administração</a>' : `
  <form class="search" action="/">${icon('search')}<input name="q" type="search" aria-label="Buscar produtos" placeholder="Buscar produtos e categorias" value="${esc(q)}"></form>
  <a class="saved" href="/?favoritos">${icon('heart')} Favoritos</a>`}</div></header>
  <main class="wrap">${body}</main><footer class="wrap">A compra é feita na loja parceira. Podemos receber comissão pelos links de afiliado, sem custo extra para você.</footer></html>`
}
const heart = p => `<button class="heart" data-save="${p.id}" aria-label="Favoritar ${esc(p.name)}" aria-pressed="false">${icon('heart')}</button>`
const photo = (p,i = 0) => `<img src="${esc(p.images[i])}" alt="${esc(p.name)}">`
function cards(items) {
  return `<div class="grid">${items.map(p => `<article data-product="${p.id}">${heart(p)}
    <a href="/produto/${p.id}">${photo(p)}<div class="info"><small>${esc(p.category)}</small>
    <h3>${esc(p.name)}</h3><span>${p.demo ? 'Exemplo · ' : ''}${esc(p.offers[0][0])} ${icon('arrow')}</span></div></a></article>`).join('')}</div>`
}
function hero(items) {
  if (!items.length) return ''
  return `<section class="hero" aria-label="Destaques">${items.map((p,i) => `
    <div class="slide ${p.images[0] === '/public/0.jpg' ? 'yellow' : ''}" ${i ? 'hidden' : ''}>
    ${photo(p)}<div class="copy"><strong>✦ &nbsp; DESTAQUE DA VEZ</strong><h1>${esc(p.name)}</h1>
    <p>${esc(p.summary)}</p><a class="btn" href="/produto/${p.id}">Ver produto ${icon('arrow')}</a></div></div>`).join('')}
    ${items.length > 1 ? `<div class="controls"><button aria-label="Anterior" data-step="-1">${icon('back')}</button><button aria-label="Próximo" data-step="1">${icon('next')}</button></div>
    <div class="dots">${items.map((_,i) => `<button data-slide="${i}" aria-label="Destaque ${i+1}" aria-pressed="${!i}"></button>`).join('')}</div>` : ''}</section>`
}
const normalize = s => s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'')
export function home(all, params) {
  const q = params.get('q')?.trim() || ''
  const cat = params.get('categoria')
  const saved = params.has('favoritos')
  const items = all.filter(p => (!cat || cat === p.category) &&
    normalize([p.name,p.category,p.summary,p.description,p.specs].join(' ')).includes(normalize(q)))
  const title = saved ? 'Favoritos' : q ? 'Resultados para “' + q + '”' : cat || 'Todos os produtos'
  const nav = ['', ...categories(all)].map(c => {
    const query = new URLSearchParams(params)
    if (c) query.set('categoria',c)
    else query.delete('categoria')
    return `<a class="${c === (cat || '') ? 'active' : ''}" href="/?${esc(query)}">${c ? esc(c) : icon('grid') + ' Todas'}</a>`
  }).join('')
  return page(title, `<nav>${nav}</nav>
    ${!cat && !q && !saved ? hero(all.filter(p => p.featured)) : ''}
    <div class="row"><h2>${esc(title)}</h2>${q || saved || cat ? '<a href="/">Ver tudo</a>' : ''}</div>
    <section ${saved ? 'id="favorites"' : ''}>${cards(items)}
    <p id="empty" ${items.length ? 'hidden' : ''}>${saved ? 'Toque no coração para guardar produtos neste navegador.' : 'Nenhum produto encontrado.'}</p></section>`,q)
}
function video([author,link]) {
  const url = new URL(link)
  const id = url.hostname === 'youtu.be' ? url.pathname.slice(1) :
    /^(www\.|m\.)?youtube\.com$/.test(url.hostname) ? url.searchParams.get('v') || url.pathname.split('/')[2] : ''
  return `<div>${/^[\w-]{11}$/.test(id) ? `<iframe loading="lazy" allowfullscreen title="${esc(author)}" src="https://www.youtube-nocookie.com/embed/${id}"></iframe>` : ''}
    <a class="source" target="_blank" rel="noopener" href="${esc(link)}">▷ Vídeo de ${esc(author)} · ${esc(url.hostname)} ↗</a></div>`
}
export function detail(p, all) {
  const related = all.filter(item => item.id !== p.id && item.category === p.category).slice(0,4)
  return page(p.name, `<nav><a href="/">Início</a> / <a href="/?categoria=${encodeURIComponent(p.category)}">${esc(p.category)}</a></nav>
  <section class="detail"><div class="gallery">${heart(p)}${photo(p)}
  ${p.images.length > 1 ? p.images.map((_,i) => `<button data-photo="${i}" aria-label="Foto ${i+1}">${photo(p,i)}</button>`).join('') : ''}</div>
  <div><small>${esc(p.category)}</small><h1>${esc(p.name)}</h1><p>${esc(p.summary)}</p>
  ${p.demo ? '<p>Produto de exemplo. Os links abrem buscas nas lojas.</p>' : ''}
  ${p.offers.map(([store,url]) => `<a class="btn offer" href="${esc(url)}" rel="sponsored noopener" target="_blank">${p.demo ? 'Buscar' : 'Ver oferta'} na loja ${esc(store)} ↗</a>`).join('')}
  <p>Confira preço, frete e disponibilidade na loja parceira.</p></div></section>
  <section class="details"><div><h2>Sobre o produto</h2><p>${esc(p.description)}</p></div>
  ${p.specs ? `<div><h2>Características</h2>${p.specs.split('\n').map(line => `<p class="spec">${esc(line)}</p>`).join('')}</div>` : ''}</section>
  ${p.videos.length ? '<h2>Vídeos</h2><div class="details">' + p.videos.map(video).join('') + '</div>' : ''}
  ${related.length ? '<h2>Na mesma categoria</h2>' + cards(related) : ''}`)
}
const token = csrf => `<input type="hidden" name="csrf" value="${csrf}">`
export function admin(all, csrf) {
  return page('Administração', `<div class="row"><h2>Produtos (${all.length})</h2><a class="btn" href="?editar=novo">+ Novo produto</a></div>
  ${all.some(p => p.demo) ? `<form method="post">${token(csrf)}<button class="danger" name="action" value="clear">Remover todos os exemplos</button></form>` : ''}
  ${all.map(p => `<a class="row listing" href="?editar=${p.id}"><div>${esc(p.name)}<br><small>${esc(p.category)} · ${p.demo ? 'Exemplo · ' : ''}${p.published ? 'Publicado' : 'Rascunho'}</small></div>Editar</a>`).join('')}`, '', true)
}
function links(key,title,placeholder,values = []) {
  return `<fieldset><legend>${title}</legend>${[...values,['','']].map(([name,url]) =>
    `<div class="pair"><input aria-label="${placeholder}" name="${key}" placeholder="${placeholder}" value="${esc(name)}"><input type="url" aria-label="Link" name="${key}Url" placeholder="https://…" value="${esc(url)}"><button type="button" data-remove>Remover</button></div>`).join('')}
    <button type="button" data-add>+ Adicionar</button></fieldset>`
}
export function edit(p = {}, all, csrf) {
  return page('Produto', `<form class="editor" method="post" enctype="multipart/form-data">${token(csrf)}
    <h2>${p.id ? 'Editar' : 'Novo'} produto</h2><input type="hidden" name="id" value="${p.id || ''}">
    <label>Nome<input required name="name" value="${esc(p.name)}"></label>
    <label>Categoria existente ou nova<input required list="cats" name="category" value="${esc(p.category)}"></label>
    <datalist id="cats">${categories(all).map(c => `<option value="${esc(c)}">`).join('')}</datalist>
    <label>Resumo para destaque<input name="summary" value="${esc(p.summary)}"></label>
    <label>Descrição detalhada<textarea rows="6" name="description">${esc(p.description)}</textarea></label>
    <label>Características (uma por linha)<textarea name="specs">${esc(p.specs)}</textarea></label>
    <div class="thumbs">${p.images?.map((_,i) => photo(p,i)).join('') || ''}</div>
    <label>Imagens (um endereço por linha, primeira foto como capa)<textarea name="images">${esc(p.images?.join('\n'))}</textarea></label>
    <label>Adicionar fotos ao final (até 25 MB por envio)<input type="file" multiple name="upload" accept="image/jpeg,image/png,image/webp,image/avif"></label>
    ${p.demo ? '<p>Troque os links de exemplo pelos seus links de afiliado para converter este exemplo em produto.</p>' : ''}
    ${links('offer','Ofertas de afiliado','Nome da loja',p.offers)}
    ${links('video','Vídeos','Autor ou canal',p.videos)}
    <label><input type="checkbox" name="featured" ${p.featured ? 'checked' : ''}> Destaque na página inicial</label>
    <label><input type="checkbox" name="published" ${p.published ? 'checked' : ''}> Publicado</label>
    <div class="row"><button class="btn">Salvar</button><a href="/admin">Cancelar</a>
    ${p.id ? '<button class="danger" formnovalidate name="action" value="delete">Excluir</button>' : ''}</div>
  </form>`, '', true)
}
