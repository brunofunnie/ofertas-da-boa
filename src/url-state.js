import {useEffect, useState} from 'react';

// Estado guardado na URL: sobrevive a atualizar a tela e acompanha voltar/avançar do navegador.
export function useUrlParam(name, fallback, valid) {
  const read = () => { const value = new URLSearchParams(location.search).get(name); return value !== null && valid(value) ? value : fallback; };
  const [value, setValue] = useState(read);
  useEffect(() => { const sync = () => setValue(read()); addEventListener('popstate', sync); return () => removeEventListener('popstate', sync); }, []);
  function change(next) {
    if (next === value) return;
    const url = new URL(location.href);
    url.searchParams.set(name, next);
    history.pushState(null, '', url);
    setValue(next);
  }
  return [value, change];
}
