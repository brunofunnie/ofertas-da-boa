"""Consulta pontual do anúncio por identificador, sem pesquisa textual."""
import json
import re
import sys
import time
from decimal import Decimal
from pathlib import Path
from urllib.parse import urlsplit
import ofertas


def centavos(valor, minimo=False):
    cents = Decimal(str(valor))*100
    if cents.is_finite() and 0 < cents <= 999999999 and cents == int(cents):
        return {'centavos':int(cents),'minimo':minimo}


def consultar(alvo, config):
    url = alvo['pagina']
    loja = alvo['loja']
    if not ofertas.dominio_valido(url, loja):
        return
    u = urlsplit(url)
    minimo = False
    if loja == ofertas.ML:
        wid = ofertas.codigo_ml(url)
        if not wid:
            return
        if not config.get('MELI_ACCESS_TOKEN'):
            link = alvo.get('link','')
            if urlsplit(link).hostname != 'meli.la' or not all(
                    config.get('EVERYTHING_HELPER_MCP_'+k) for k in ('URL','TOKEN')):
                return
            destaque = ofertas.destaque_ml(link,wid,config)
            return centavos(destaque['valor']) if destaque else None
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
