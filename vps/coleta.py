"""Confere os links colados em Links pendentes e lê o catálogo do Barone. Não publica nada."""
import html
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, build_opener

import ofertas

SITE = 'http://wordpress/?rest_route=/ofertas/v1/coleta'
BARONE = 'https://eusoubarone.link/'
TENTATIVAS = 5
falhas = {}


def site(dados=None):
    req = Request(SITE, data=json.dumps(dados).encode() if dados else None,
                  headers={'Content-Type':'application/json','X-Coleta-Token':os.environ['COLETA_TOKEN']})
    with build_opener(ofertas.SemRedirecionamento).open(req, timeout=60) as r:
        return json.load(r)


def itens_barone(pagina):
    """Número, nome e redirecionador de cada produto, na ordem do catálogo."""
    produtos = {}
    for go, bloco in re.findall(r'<a href="(/go/\d+)"[^>]*>(.*?)</a>', pagina, re.I | re.S):
        titulo = re.search(r'<h3\b[^>]*>([^<]+)</h3>', bloco, re.I)
        match = titulo and re.fullmatch(r'(.+?)\s*#(\d+)\s*', html.unescape(titulo[1]).strip())
        if match:
            produtos.setdefault(int(match[2]), (match[1].strip(), go))
    return produtos


def anuncio_barone(go):
    """O redirecionador só identifica o anúncio. O link de afiliado do criador é descartado."""
    try:
        return ofertas.anuncio_exato(ofertas.redirecionamento(urljoin(BARONE, go)), os.environ) or ''
    except Exception as exc:
        print('Anúncio do catálogo indisponível:', type(exc).__name__, flush=True)
        return ''


def coletar_barone(ultimo, origens):
    produtos = itens_barone(ofertas.consultar(BARONE, headers=ofertas.NAVEGADOR, pagina=True))
    if not produtos:
        raise ValueError('Catálogo sem títulos reconhecíveis.')
    # A ordem do catálogo indica recência. Há números antigos fora de sequência.
    numeros = list(produtos)
    novos = numeros[:numeros.index(ultimo)] if ultimo in numeros else numeros[:5]
    novos = novos[::-1][:5]
    total = 0
    for n in novos:
        nome, go = produtos[n]
        origem = f'Barone #{n}'
        if origem not in origens:
            site({'acao':'novo','origem':origem,'nome':nome,'pagina':anuncio_barone(go)})
            total += 1
    site({'acao':'leitura','ultimo':novos[-1] if novos else ultimo,'resultado':f'{total} produto(s) novo(s).'})


def centavos(valor):
    return int((Decimal(valor) * 100).to_integral_value(rounding=ROUND_HALF_UP))


def conferir(item):
    chave = (item['id'], item['link'])
    try:
        motivo, foto, valor = ofertas.conferir_link(item['loja'], item['pagina'], item['link'], os.environ)
        falhas.pop(chave, None)
    except Exception as exc:
        print('Link não conferido:', type(exc).__name__, flush=True)
        falhas[chave] = falhas.get(chave, 0) + 1
        if falhas[chave] < TENTATIVAS:
            return
        del falhas[chave]
        motivo, foto, valor = 'Não consegui abrir este link agora. Confira de novo mais tarde.', '', None
    resultado = {'acao':'conferido','id':item['id'],'link':item['link'],'pagina':item['pagina'],'motivo':motivo,'foto':foto}
    if not motivo and valor is not None:
        resultado['preco'] = centavos(valor)
    return resultado


def atualizar_preco(item):
    chave = (item['id'], item['link'])
    try:
        motivo, _, valor = ofertas.conferir_link(item['loja'], item['pagina'], item['link'], os.environ)
        falhas.pop(chave, None)
    except Exception as exc:
        print('Preço não coletado:', type(exc).__name__, flush=True)
        falhas[chave] = falhas.get(chave, 0) + 1
        if falhas[chave] < TENTATIVAS:
            return
        del falhas[chave]
        motivo, valor = 'Não consegui ler o preço agora.', None
    return {'acao':'preco','id':item['id'],'link':item['link'],'pagina':item['pagina'],
            'preco': centavos(valor) if (not motivo and valor is not None) else None}


def ciclo(ler_catalogo):
    fila = site()
    with ThreadPoolExecutor(6) as grupo:
        for resultado in grupo.map(conferir, fila['conferir'][:40]):
            if resultado:
                site(resultado)
        for resultado in grupo.map(atualizar_preco, fila.get('precos', [])):
            if resultado:
                site(resultado)
    if ler_catalogo:
        try:
            coletar_barone(fila['barone'], set(fila['origens']))
        except Exception as exc:
            print('Catálogo indisponível:', type(exc).__name__, flush=True)
            site({'acao':'leitura','resultado':'Catálogo indisponível. Nova tentativa em 30 minutos.'})


if __name__ == '__main__':
    for linha in Path('/run/secrets/coleta').read_text().splitlines():
        if '=' in linha:
            chave, valor = linha.strip().split('=', 1)
            os.environ[chave] = valor
    proxima = 0
    while True:
        try:
            hora = time.monotonic() >= proxima
            ciclo(hora)
            if hora:
                proxima = time.monotonic() + 1800
        except Exception as exc:
            print('Site indisponível:', type(exc).__name__, flush=True)
        time.sleep(10)
