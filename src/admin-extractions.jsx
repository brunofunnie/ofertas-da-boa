import React, { useEffect, useRef, useState } from 'react';
import { IconCalendar, IconChevronLeft, IconChevronRight, IconExternalLink, IconZoomIn, IconZoomOut } from '@tabler/icons-react';
import { post } from './admin-panels.jsx';
import { useUrlParam } from './url-state.js';
import { groupExtractions, defaultRun, today, isDay, runsOfDay, imagesPerDay, monthGrid, shiftMonth, clampPan, zoomPan, centerPan, projectBox } from './extraction-groups.js';
const money = value => value == null ? '–' : value.toLocaleString('pt-BR', {style:'currency', currency:'BRL'});
const when = value => new Date(`${value.replace(' ','T')}Z`).toLocaleString('pt-BR', {dateStyle:'short', timeStyle:'short'});
const states = {active:'Ativa · preços no site', audit:'Em auditoria · preços ocultos', replaced:'Substituída · preços ocultos', rejected:'Reprovada · não será reprocessada'};

function RerunForm({ run, onDone, onError }) {
  const [provider, setProvider] = useState('gemini'), [baseUrl, setBaseUrl] = useState('https://api.openai.com/v1'), [model, setModel] = useState(''), [models, setModels] = useState([]), [busy, setBusy] = useState(false), [presets, setPresets] = useState([]), [preset, setPreset] = useState('');
  useEffect(() => { fetch('/api/ai-config').then(r => r.ok ? r.json() : null).then(config => { if (!config) return; setProvider(config.provider); setBaseUrl(config.openai.base_url); setPresets(config.presets || []); setPreset(config.presets?.find(item => !item.active)?.id || ''); }).catch(() => {}); }, []);
  async function listModels() { setBusy(true); try { setModels((await post('ai-models', {provider, base_url:baseUrl, api_key:''})).models); } catch (e) { onError(e.message); } finally { setBusy(false); } }
  async function submit(event) { event.preventDefault(); setBusy(true); try { await post('admin/extraction/rerun', preset ? {id:run.id, preset} : {id:run.id, provider, base_url:baseUrl, model}); await onDone(); } catch (e) { onError(e.message); } finally { setBusy(false); } }
  return <form className="extraction-rerun" onSubmit={submit}>
    <label>Preset<select value={preset} onChange={e => setPreset(e.target.value)} disabled={busy}>{presets.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}<option value="">Manual</option></select></label>
    {!preset && <><label>Provedor<select value={provider} onChange={e => { setProvider(e.target.value); setModels([]); }} disabled={busy}><option value="gemini">Gemini</option><option value="openai">OpenAI compatível</option></select></label>
    {provider === 'openai' && <label>URL da API<input type="url" value={baseUrl} onChange={e => setBaseUrl(e.target.value)} required disabled={busy}/></label>}
    <label>Modelo<input list={`rerun-models-${run.id}`} value={model} onChange={e => setModel(e.target.value)} required disabled={busy} placeholder="nome do modelo"/><datalist id={`rerun-models-${run.id}`}>{models.map(m => <option key={m} value={m}/>)}</datalist></label>
    <button type="button" className="product-cancel" onClick={listModels} disabled={busy}>Listar modelos</button></>}
    <button type="submit" className="primary" disabled={busy || (!preset && !model)}>{busy ? 'Executando…' : 'Executar'}</button>
  </form>;
}

// Abre para dentro da janela: acima de caixas na parte de baixo e à esquerda das que estão à direita.
function BoxTooltip({ product, box }) {
  const [top, left, bottom, right] = box;
  const vertical = bottom > 700 ? {bottom:`${100 - top / 10}%`} : {top:`${bottom / 10}%`};
  const horizontal = left > 500 ? {right:`${100 - right / 10}%`} : {left:`${left / 10}%`};
  return <div className="extraction-tooltip" role="tooltip" style={{...vertical, ...horizontal}}><strong>{product.name || 'sem nome'}</strong><span>{money(product.price)}{product.price_unit === 'kg' ? '/kg' : ''}</span>{product.club_price != null && <span>Clube {money(product.club_price)}</span>}</div>;
}

function Minimap({ src, pan, scale, onMove }) {
  const move = event => {
    if (event.type === 'pointermove' && !event.buttons) return;
    const area = event.currentTarget.getBoundingClientRect();
    onMove(centerPan((event.clientX - area.left) / area.width, (event.clientY - area.top) / area.height, scale));
  };
  return <div className="extraction-minimap" aria-hidden="true" onPointerDown={event => { event.stopPropagation(); event.currentTarget.setPointerCapture(event.pointerId); move(event); }} onPointerMove={move}><img src={src} alt="" draggable={false}/><span style={{left:`${-pan.x / scale * 100}%`, top:`${-pan.y / scale * 100}%`, width:`${100 / scale}%`, height:`${100 / scale}%`}}/></div>;
}

const zooms = [1, 1.5, 2, 3, 4];

function Run({ run, onChanged, onError }) {
  const [zoom, setZoom] = useState(0), [pan, setPan] = useState({x:0, y:0}), [ratio, setRatio] = useState(null), [dragging, setDragging] = useState(false), drag = useRef(null);
  const scale = zooms[zoom], moved = zoom > 0 || pan.x !== 0 || pan.y !== 0, image = `/api/admin/extraction-image/${run.image_hash}`, proof = run.mime && !run.mime.startsWith('image/');
  function changeZoom(next) { setPan(zoomPan(pan, scale, zooms[next])); setZoom(next); }
  function startDrag(event) { if (event.button !== 0) return; event.currentTarget.setPointerCapture(event.pointerId); drag.current = {startX:event.clientX, startY:event.clientY, ...pan}; setDragging(true); }
  function moveDrag(event) { const start = drag.current; if (start) setPan(clampPan({x:start.x + (event.clientX - start.startX) / event.currentTarget.clientWidth, y:start.y + (event.clientY - start.startY) / event.currentTarget.clientHeight}, scale)); }
  function endDrag() { drag.current = null; setDragging(false); }
  const [active, setActive] = useState(-1), [rerun, setRerun] = useState(false), [busy, setBusy] = useState(false);
  const boxes = run.products.map((product, index) => product.box ? {index, box:product.box} : null).filter(Boolean);
  async function setState(state) { setBusy(true); try { const result = await post('admin/extraction/state', {id:run.id, state}); await onChanged(state === 'active' ? `Leitura aprovada · ${result.saved} ofertas liberadas` : state === 'rejected' ? 'Leitura reprovada · imagem bloqueada' : 'Leitura em auditoria · preços ocultos'); } catch (e) { onError(e.message); } finally { setBusy(false); } }
  return <>
    <div className="extraction-meta"><span className={`extraction-state state-${run.state}`}>{states[run.state] || run.state}</span><span>{when(run.created_at)}</span>{run.valid_until && <span>válido até {run.valid_until}</span>}{run.is_promotion === false && <span>sem promoção</span>}{run.error && <span className="extraction-error">{run.error}</span>}{run.invalid && <span className="extraction-error">resposta inválida</span>}
      <span className="extraction-actions">{run.state !== 'active' && !run.error && !run.invalid && <button type="button" className="primary" disabled={busy} onClick={() => setState('active')}>Aprovar e liberar preços</button>}{run.state === 'active' && <button type="button" className="product-cancel" disabled={busy} onClick={() => setState('audit')}>Colocar em auditoria</button>}{run.state !== 'rejected' && !run.error && <button type="button" className="product-cancel" disabled={busy} onClick={() => setState('rejected')}>Reprovar</button>}{!run.degraded && !proof && <button type="button" className="product-cancel" disabled={busy} onClick={() => setRerun(v => !v)}>Reexecutar com outro modelo</button>}</span></div>
    {run.degraded && <p className="extraction-sample" role="note">Amostra em baixa qualidade, guardada como prova da auditoria. Não reflete a qualidade da imagem original, que foi apagada.</p>}
    {rerun && <RerunForm run={run} onError={onError} onDone={async () => { setRerun(false); await onChanged('Reexecução iniciada · pode levar alguns minutos'); }}/>}
    <div className="extraction-body">
      {proof ? <div className="extraction-visual"><a className="product-cancel" href={image} target="_blank" rel="noreferrer">Abrir resposta original do site</a></div> : <div className="extraction-visual"><div className="extraction-zoom" role="group" aria-label="Zoom da imagem"><button type="button" aria-label="Diminuir zoom" disabled={zoom === 0} onClick={() => changeZoom(zoom - 1)}><IconZoomOut size={18} aria-hidden="true"/></button><button type="button" className="extraction-zoom-level" aria-label="Voltar para 100%" disabled={!moved} onClick={() => { setZoom(0); setPan({x:0, y:0}); }}>{scale * 100}%</button><button type="button" aria-label="Aumentar zoom" disabled={zoom === zooms.length - 1} onClick={() => changeZoom(zoom + 1)}><IconZoomIn size={18} aria-hidden="true"/></button></div>
      <div className={`extraction-image${zoom ? ' zoomed' : ''}${dragging ? ' dragging' : ''}`} style={ratio ? {aspectRatio:ratio} : undefined} onPointerDown={startDrag} onPointerMove={moveDrag} onPointerUp={endDrag} onPointerCancel={endDrag}>
        <div className="extraction-canvas" style={{left:`${pan.x * 100}%`, top:`${pan.y * 100}%`, width:`${scale * 100}%`}}><img src={image} alt="" loading="lazy" draggable={false} onLoad={event => setRatio(event.currentTarget.naturalWidth / event.currentTarget.naturalHeight)}/>{boxes.map(({index, box:[top, left, bottom, right]}) => <div key={index} className={`extraction-box${active === index ? ' active' : ''}`} style={{top:`${top / 10}%`, left:`${left / 10}%`, height:`${(bottom - top) / 10}%`, width:`${(right - left) / 10}%`}} onMouseEnter={() => setActive(index)} onMouseLeave={() => setActive(-1)}><span>{index + 1}</span></div>)}</div>
        {run.products[active]?.box && !dragging && <BoxTooltip product={run.products[active]} box={projectBox(run.products[active].box, pan, scale)}/>}
        {moved && <Minimap src={image} pan={pan} scale={scale} onMove={setPan}/>}
      </div></div>}
      <table className="extraction-table"><thead><tr><th>#</th><th>Produto</th><th>Preço</th><th>Clube</th><th>Un.</th></tr></thead><tbody>
        {run.products.length ? run.products.map((product, index) => <tr key={index} className={active === index ? 'active' : ''} onMouseEnter={() => setActive(index)} onMouseLeave={() => setActive(-1)}><td className="num">{index + 1}</td><td>{product.name || <em>sem nome</em>}</td><td className="num">{money(product.price)}</td><td className="num">{money(product.club_price)}</td><td>{product.price_unit}</td></tr>) : <tr><td colSpan="5" className="extraction-empty">{run.error ? `Leitura falhou: ${run.error}` : 'Nenhum produto extraído'}</td></tr>}
      </tbody></table>
    </div>
  </>;
}

function ImageGroup({ group, onChanged, onError }) {
  const [selected, setSelected] = useState(() => defaultRun(group.runs).id);
  const run = group.runs.find(r => r.id === selected) || defaultRun(group.runs);
  return <article className="extraction">
    <header className="extraction-header">{group.source && <a href={group.source} target="_blank" rel="noreferrer noopener"><IconExternalLink size={14} aria-hidden="true"/> origem</a>}
      <div className="extraction-tabs" role="tablist">{group.runs.map(r => <button key={r.id} type="button" role="tab" aria-selected={r.id === run.id} className={`extraction-tab${r.id === run.id ? ' active' : ''}`} onClick={() => setSelected(r.id)}><span className={`status-dot state-${r.error ? 'failed' : r.state}`} aria-hidden="true"/>{r.model || 'modelo?'}<small>{r.error ? 'falhou' : when(r.created_at)}</small></button>)}</div></header>
    <Run key={run.id} run={run} onChanged={onChanged} onError={onError}/>
  </article>;
}

function StoreGroups({ stores, list, onChanged, onError }) {
  return list.map(({store, images}) => {
    const audit = images.filter(image => image.runs.some(r => r.state === 'audit' && !r.error)).length;
    return <details key={store} className="extraction-store"><summary><strong>{stores[store]?.[0] || store}</strong><span>{images.length} {images.length === 1 ? 'imagem' : 'imagens'}</span>{audit > 0 && <span className="extraction-state state-audit">{audit} em auditoria</span>}</summary>{images.map(group => <ImageGroup key={group.key} group={group} onChanged={onChanged} onError={onError}/>)}</details>;
  });
}

const weekdays = ['D','S','T','Q','Q','S','S'];
const monthName = month => new Date(`${month}-15T12:00:00Z`).toLocaleDateString('pt-BR', {month:'long', year:'numeric', timeZone:'UTC'});
const dayName = day => new Date(`${day}T12:00:00Z`).toLocaleDateString('pt-BR', {day:'numeric', month:'long', timeZone:'UTC'});

function ReadingsCalendar({ day, onSelect, counts }) {
  const [month, setMonth] = useState(day.slice(0, 7)), current = today();
  const {blanks, days} = monthGrid(month);
  const go = value => { setMonth(value.slice(0, 7)); onSelect(value); };
  return <section className="readings-calendar" aria-label="Calendário de leituras">
    <header><button type="button" onClick={() => setMonth(shiftMonth(month, -1))} aria-label="Mês anterior"><IconChevronLeft size={18} aria-hidden="true"/></button><strong>{monthName(month)}</strong><button type="button" onClick={() => setMonth(shiftMonth(month, 1))} aria-label="Próximo mês"><IconChevronRight size={18} aria-hidden="true"/></button>{day !== current && <button type="button" className="readings-today" onClick={() => go(current)}>Hoje</button>}</header>
    <div className="readings-grid">{weekdays.map((label, index) => <span key={index} className="readings-weekday" aria-hidden="true">{label}</span>)}{Array.from({length:blanks}, (_, index) => <span key={`b${index}`}/>)}{days.map(item => { const count = counts.get(item) || 0; return <button key={item} type="button" aria-pressed={item === day} aria-label={`${dayName(item)}: ${count} ${count === 1 ? 'imagem' : 'imagens'}`} className={`readings-day${count ? ' has-readings' : ''}${item === day ? ' active' : ''}${item === current ? ' today' : ''}`} onClick={() => go(item)}>{Number(item.slice(8))}</button>; })}</div>
  </section>;
}

function ReadingsPicker({ day, onSelect, counts }) {
  const [open, setOpen] = useState(false), root = useRef(null);
  useEffect(() => {
    if (!open) return;
    const close = event => { if (event.type === 'keydown' ? event.key === 'Escape' : !root.current.contains(event.target)) setOpen(false); };
    document.addEventListener('pointerdown', close); document.addEventListener('keydown', close);
    return () => { document.removeEventListener('pointerdown', close); document.removeEventListener('keydown', close); };
  }, [open]);
  return <div className="readings-picker" ref={root}>
    <button type="button" className="readings-toggle" aria-label="Escolher dia" aria-expanded={open} onClick={() => setOpen(value => !value)}><IconCalendar size={20} aria-hidden="true"/></button>
    {open && <ReadingsCalendar day={day} counts={counts} onSelect={value => { onSelect(value); setOpen(false); }}/>}
  </div>;
}

export function ExtractionsPanel({ stores, onMessage }) {
  const [day, setDay] = useUrlParam('day', today(), isDay), [view, setView] = useUrlParam('view', 'priced', value => value === 'priced' || value === 'empty');
  const [items, setItems] = useState([]), [error, setError] = useState(''), [loading, setLoading] = useState(true), [running, setRunning] = useState([]), watched = useRef([]);
  async function load() {
    setError('');
    try {
      const response = await fetch('/api/admin/extractions', {cache:'no-store'});
      if (!response.ok) throw Error('Não foi possível carregar as leituras.');
      const {extractions, rerunning} = await response.json(), active = extractions.filter(run => rerunning.includes(run.id));
      const latestOf = run => extractions.find(other => other.image_hash === run.image_hash);
      for (const {id, image_hash, after} of watched.current) {
        if (rerunning.includes(id)) continue;
        const latest = latestOf({image_hash});
        onMessage?.(latest.id === after ? 'Reexecução interrompida antes de terminar' : latest.error ? `Reexecução falhou: ${latest.error}` : 'Leitura reexecutada · nova aba em auditoria');
      }
      watched.current = active.map(run => ({id:run.id, image_hash:run.image_hash, after:latestOf(run).id}));
      setItems(extractions); setRunning(active);
    } catch (e) { setError(e.message); } finally { setLoading(false); }
  }
  useEffect(() => { load(); }, []);
  useEffect(() => { if (!running.length) return; const timer = setInterval(load, 5000); return () => clearInterval(timer); }, [running.length > 0]);
  const groups = groupExtractions(runsOfDay(items, day)), list = groups[view];
  const handlers = {onError:async message => { await load(); setError(message); }, onChanged:async message => { await load(); onMessage?.(message); }};
  return <div className="extractions-panel">
    <div className="readings-bar"><h2 className="readings-heading">Leituras de {dayName(day)}</h2><ReadingsPicker day={day} onSelect={setDay} counts={imagesPerDay(items)}/></div>
    <div className="extraction-views" role="tablist">{[['priced','Com preços',groups.pricedCount],['empty','Sem preços',groups.emptyCount]].map(([id, label, count]) => <button key={id} type="button" role="tab" aria-selected={view === id} className={`extraction-tab${view === id ? ' active' : ''}`} onClick={() => setView(id)}>{label}<small>{count}</small></button>)}</div>
    {running.length > 0 && <p className="extraction-sample" role="status">Reexecutando {running.length === 1 ? 'a leitura' : `${running.length} leituras`} de {[...new Set(running.map(run => stores[run.store]?.[0] || run.store))].join(', ')}. Pode levar alguns minutos.</p>}
    {error && <p className="catalog-table-error" role="alert">{error}</p>}
    <StoreGroups stores={stores} list={list} {...handlers}/>
    {!list.length && !loading && !error && <p className="extraction-empty">{view === 'priced' ? 'Nenhuma leitura com preços neste dia.' : 'Nenhuma imagem sem preços neste dia.'}</p>}
  </div>;
}
