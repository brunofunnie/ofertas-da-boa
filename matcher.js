const packaging = new Set(['pacote','pct','embalagem','pote','frasco','garrafa','sache','bandeja','unidade','unidades','peca','de','do','da','com','em','e']);

export function productKey(name) {
  let text = name.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  text = text.replace(/(\d+)\s*[x×]\s*(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l)\b/g, (_, count, amount, unit) => `${count} un ${amount} ${unit}`);
  text = text.replace(/(\d+(?:[.,]\d+)?)\s*(kg|g|ml|l|unidades|unidade|un)\b/g, (_, raw, unit) => {
    const amount = Number(raw.replace(',', '.'));
    if (unit === 'kg') return ` ${amount * 1000}g `;
    if (unit === 'l') return ` ${amount * 1000}ml `;
    if (['unidade','unidades','un'].includes(unit)) return ` ${amount}un `;
    return ` ${amount}${unit} `;
  });
  const tokens = (text.match(/\d+(?:\.\d+)?(?:g|ml|un)\b|[a-z]+|\d+/g) || []).filter(t => !packaging.has(t));
  const quantities = tokens.filter(t => /^\d+(?:\.\d+)?(?:g|ml|un)$/.test(t));
  const names = tokens.filter(t => !quantities.includes(t));
  // shortcut: only explicit quantities and identical meaningful words match; use verified catalog identifiers for broader matching.
  if (!quantities.length || names.length < 2) return null;
  return [...names.sort(), ...quantities.sort()].join(' ');
}

const quantity = token => /^\d+(?:\.\d+)?(?:g|ml|un)$/.test(token);
const noise = new Set(['cada']);
// Tokens iguais ou a uma edição de distância (erro de leitura da IA: "assa"/"asa").
const close = (a, b) => { if (a === b) return true; if (Math.min(a.length, b.length) < 3 || Math.abs(a.length - b.length) > 1) return false; let i = 0; while (i < a.length && a[i] === b[i]) i++; return a.slice(i + 1) === b.slice(i + 1) || a.slice(i + 1) === b.slice(i) || a.slice(i) === b.slice(i + 1); };
export const keyParts = key => { const tokens = key.split(' '); return {names:tokens.filter(t => !quantity(t)), amounts:tokens.filter(quantity).join(' ')}; };
// ponytail: só funde nomes com as mesmas palavras; palavras a mais (sabor, tipo, "asa fácil") exigem um juiz (IA), heurística de contenção fundiu 17% do catálogo errado.
export function similarKey(key, candidates) {
  const a = keyParts(key), unmatched = (x, y) => x.filter(t => !noise.has(t) && !y.some(u => close(t, u)));
  for (const candidate of candidates) {
    const b = keyParts(candidate);
    if (b.amounts === a.amounts && !unmatched(a.names, b.names).length && !unmatched(b.names, a.names).length) return candidate;
  }
  return null;
}
