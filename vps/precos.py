"""Consulta pontual do anúncio por identificador, sem pesquisa textual."""
import json
import re
import sys
import time
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import ofertas


def codigo_ml(url):
    u = urlsplit(url)
    match = re.match(r'/MLB-?(\d+)(?:-|/|$)',u.path)
    wid = 'MLB'+match[1] if match else parse_qs(u.fragment).get('wid',[''])[0]
    return wid if re.fullmatch(r'MLB\d+',wid) else ''


def centavos(valor, minimo=False):
    cents = Decimal(str(valor))*100
    if cents.is_finite() and 0 < cents <= 999999999 and cents == int(cents):
        return {'centavos':int(cents),'minimo':minimo}


def ler_pagina(url, config, seletores):
    corpo = json.dumps({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{
        'name':'web_scraper','arguments':{'url':url,'onlyMainContent':False,'timeoutMs':15000,
                                          'selectors':seletores}}}).encode()
    result = ofertas.consultar(config['EVERYTHING_HELPER_MCP_URL'],corpo,{
        'Content-Type':'application/json','Accept':'application/json, text/event-stream',
        'User-Agent':'mcp-client/1.0','Authorization':'Bearer '+config['EVERYTHING_HELPER_MCP_TOKEN']})['result']
    if result.get('isError'):
        raise RuntimeError('helper recusou a consulta')
    return json.loads(result['content'][0]['text'])


def destaque_ml(link, esperado, config):
    """Lê o produto em destaque do link curto. Os demais cartões da página são recomendações."""
    d = ler_pagina(link,config,{
        'titulos':{'selector':'.poly-component__title','all':True},
        'links':{'selector':'a.poly-component__title, .poly-component__title a','attr':'href','all':True},
        'precos':{'selector':'.poly-price__current .andes-money-amount','all':True}})
    host = urlsplit(d['finalUrl']).hostname or ''
    dados = d.get('extracted') or {}
    if d['statusCode'] != 200 or host != 'www.mercadolivre.com.br' or not all(
            dados.get(k) for k in ('titulos','links','precos')):
        return
    titulo, url, preco = (dados[k][0] for k in ('titulos','links','precos'))
    if 'card-featured' not in url or codigo_ml(url) != esperado:
        return
    # O resumo da página repete título e preço do destaque. Os dois precisam concordar.
    resumo = re.search(r'! (.+) - R\$\s*([\d.]+(?:,\d{1,2})?) no Mercado Livre',d['content'].get('excerpt') or '')
    cartao = re.fullmatch(r'R\$\s*([\d.]+(?:,\d{1,2})?)',preco.strip())
    if not resumo or not cartao or ofertas.normal(resumo[1]) != ofertas.normal(titulo):
        return
    valores = [Decimal(m.replace('.','').replace(',','.')) for m in (resumo[2],cartao[1])]
    return valores[0] if valores[0] == valores[1] else None


def consultar(alvo, config):
    url = alvo['pagina']
    loja = alvo['loja']
    if not ofertas.dominio_valido(url, loja):
        return
    u = urlsplit(url)
    minimo = False
    if loja == ofertas.ML:
        wid = codigo_ml(url)
        if not wid:
            return
        if not config.get('MELI_ACCESS_TOKEN'):
            link = alvo.get('link','')
            if urlsplit(link).hostname != 'meli.la' or not all(
                    config.get('EVERYTHING_HELPER_MCP_'+k) for k in ('URL','TOKEN')):
                return
            valor = destaque_ml(link,wid,config)
            return centavos(valor) if valor else None
        base = 'https://api.mercadolibre.com/items/'+wid
        headers = {'Authorization':'Bearer '+config['MELI_ACCESS_TOKEN']}
        item = ofertas.consultar(base,headers=headers)
        if item['id'] != wid:
            return
        if item['status'] != 'active' or item.get('available_quantity') == 0:
            return {'inativo':True}
        if item.get('variations') or item.get('currency_id') != 'BRL':
            return
        price = ofertas.consultar(base+'/sale_price?context=channel_marketplace',headers=headers)
        if price['currency_id'] != 'BRL':
            return
        valor = price['amount']
    elif loja == ofertas.SHOPEE:
        m = re.search(r'(?:/product/|\-i\.)(\d+)[./](\d+)/?$',u.path)
        if not m or not config.get('SHOPEE_APP_ID'):
            return
        shop, product = map(int,m.groups())
        query = """query {productOfferV2(shopId:%d,itemId:%d,limit:1){
            nodes{shopId itemId priceMin priceMax}}}""" % (shop,product)
        rows = ofertas.graphql_shopee(query,{},config)['productOfferV2']['nodes']
        if not rows or (int(rows[0]['shopId']),int(rows[0]['itemId'])) != (shop,product):
            return
        valor = rows[0]['priceMin']
        minimo = valor != rows[0].get('priceMax')
    elif loja == ofertas.ALI:
        m = re.fullmatch(r'/item/(\d+)\.html',u.path)
        if not m or not config.get('ALIEXPRESS_APP_KEY'):
            return
        result = ofertas.api_ali('aliexpress.affiliate.productdetail.get',{
            'product_ids':m[1],'target_currency':'BRL','target_language':'PT','country':'BR'},config)
        row = result['products']['product'][0]
        if str(row['product_id']) != m[1] or row['target_sale_price_currency'] != 'BRL':
            return
        valor, minimo = row['target_sale_price'], True
    else:
        return
    return centavos(valor,minimo)


if __name__ == '__main__':
    config = dict(line.split('=',1) for line in Path('/run/secrets/coleta').read_text().splitlines() if '=' in line)
    for line in sys.stdin:
        alvo = json.loads(line)
        try:
            price = consultar(alvo,config)
            if price:
                print(json.dumps(dict(price,id=alvo['id'],chave=alvo['chave'],hora=int(time.time()))),flush=True)
            else:
                print(f"Produto {alvo['id']}: sem cotação verificável",file=sys.stderr)
        except Exception as exc:
            print(f"Produto {alvo['id']}: {type(exc).__name__}",file=sys.stderr)
