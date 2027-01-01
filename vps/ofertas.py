"""Leitura de anúncios e conferência dos links de afiliado."""
import hashlib
import hmac
import json
import re
import time
import unicodedata
from decimal import Decimal
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit, unquote, urljoin
from urllib.request import HTTPRedirectHandler, Request, build_opener

ML, SHOPEE, ALI = 'Mercado Livre', 'Shopee', 'AliExpress'
LOJAS = {ML: ('mercadolivre.com.br','mercadolivre.com','meli.la'),
         SHOPEE: ('shopee.com.br','shope.ee'), ALI: ('aliexpress.com','aliexpress.us')}
ETIQUETA_ML = 'ofertasdaboa'
NAVEGADOR = {'User-Agent':'Mozilla/5.0 (compatible; leitor/1.0)'}


class SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def consultar(url, dados=None, headers=None, pagina=False):
    req = Request(url, data=dados, headers=headers or {})
    with build_opener(SemRedirecionamento).open(req, timeout=20) as resposta:
        texto = resposta.read(4_000_000).decode('utf-8', 'replace')
        return texto if pagina else json.loads(texto)


def dominio_valido(url, loja):
    try:
        p = urlsplit(url)
    except ValueError:
        return False
    host = p.hostname or ''
    if p.path in ('', '/') or p.path.startswith(('/search','/w/wholesale-')) or host.startswith('lista.'):
        return False
    return p.scheme == 'https' and not p.username and any(
        host == d or host.endswith('.'+d) for d in LOJAS.get(loja, ())
    )


def codigo_ml(url):
    u = urlsplit(url)
    match = re.match(r'/MLB-?(\d+)(?:-|/|$)',u.path)
    wid = 'MLB'+match[1] if match else parse_qs(u.fragment).get('wid',[''])[0]
    return wid if re.fullmatch(r'MLB\d+',wid) else ''


def codigos_ml(url):
    """Anúncio e página de catálogo. O vendedor em destaque pode mudar na mesma página."""
    pagina = re.search(r'/(?:p/MLB|up/MLBU)\d+(?=/|$)',urlsplit(url).path)
    return {c for c in (codigo_ml(url),pagina and pagina[0]) if c}


def ler_pagina(url, config, seletores):
    corpo = json.dumps({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{
        'name':'web_scraper','arguments':{'url':url,'onlyMainContent':False,'timeoutMs':15000,
                                          'selectors':seletores}}}).encode()
    result = consultar(config['EVERYTHING_HELPER_MCP_URL'],corpo,{
        'Content-Type':'application/json','Accept':'application/json, text/event-stream',
        'User-Agent':'mcp-client/1.0','Authorization':'Bearer '+config['EVERYTHING_HELPER_MCP_TOKEN']})['result']
    if result.get('isError'):
        raise RuntimeError('helper recusou a consulta')
    return json.loads(result['content'][0]['text'])


def destaque_ml(link, pagina, config):
    """Lê o produto em destaque do link curto. Os demais cartões da página são recomendações.
    Sem a página esperada, aceita o anúncio que o link indicar."""
    d = ler_pagina(link,config,{
        'titulos':{'selector':'.poly-component__title','all':True},
        'links':{'selector':'a.poly-component__title, .poly-component__title a','attr':'href','all':True},
        'fotos':{'selector':'.poly-card img','attr':'src','all':True},
        'precos':{'selector':'.poly-price__current .andes-money-amount','all':True}})
    host = urlsplit(d['finalUrl']).hostname or ''
    if not pagina and host == 'www.mercadolivre.com.br' and urlsplit(d['finalUrl']).path == '/gz/account-verification':
        # A loja pediu login, mas o endereço do anúncio está no próprio redirecionamento.
        destino = parse_qs(urlsplit(d['finalUrl']).query).get('go',[''])[0]
        item = re.search(r'item_id:(MLB\d+)',unquote(destino))
        destino = destino.split('?')[0].split('#')[0]+('#wid='+item[1] if item else '')
        if dominio_valido(destino,ML) and codigos_ml(destino):
            return {'valor':None,'foto':'','titulo':'','pagina':destino}
        return
    dados = d.get('extracted') or {}
    if d['statusCode'] != 200 or host != 'www.mercadolivre.com.br' or not all(
            dados.get(k) for k in ('titulos','links','precos')):
        return
    titulo, url, preco = (dados[k][0] for k in ('titulos','links','precos'))
    codigos = codigos_ml(url)
    if 'card-featured' not in url or not codigos or (pagina and not codigos & codigos_ml(pagina)):
        return
    # O resumo da página repete título e preço do destaque. Os dois precisam concordar.
    resumo = re.search(r'! (.+) - R\$\s*([\d.]+(?:,\d{1,2})?) no Mercado Livre',d['content'].get('excerpt') or '')
    cartao = re.fullmatch(r'R\$\s*([\d.]+(?:,\d{1,2})?)',preco.strip())
    if not resumo or not cartao or normal(resumo[1]) != normal(titulo):
        return
    valores = [Decimal(m.replace('.','').replace(',','.')) for m in (resumo[2],cartao[1])]
    if valores[0] != valores[1]:
        return
    # A foto do cartão e a do resumo precisam ter o mesmo identificador. O sufixo F é o maior tamanho.
    capa = ((d.get('metadata') or {}).get('openGraph') or {}).get('image') or ''
    ident = re.fullmatch(r'https://http2\.mlstatic\.com/D_NQ_NP_(\d+-[A-Z]+\d+_\d+)-[A-Z]\.\w+',capa)
    cartao = (dados.get('fotos') or [''])[0]
    foto = ident and ('_'+ident[1]+'-') in cartao and f'https://http2.mlstatic.com/D_NQ_NP_2X_{ident[1]}-F.webp'
    wid = codigo_ml(url)
    limpa = url.split('?')[0].split('#')[0]
    if wid and codigo_ml(limpa) != wid:
        limpa += '#wid='+wid
    etiqueta = parse_qs(urlsplit(d['finalUrl']).query).get('matt_word',[''])[0]
    return {'valor':valores[0],'foto':foto or '','titulo':titulo,'pagina':limpa,'etiqueta':etiqueta}


def ids_loja(url):
    """Identifica o anúncio da Shopee ou do AliExpress pelo caminho."""
    path = unquote(urlsplit(url).path)
    match = (re.fullmatch(r'/(?:product|opaanlp)/(\d+)/(\d+)/?',path) or re.search(r'-i\.(\d+)\.(\d+)$',path)
             if dominio_valido(url,SHOPEE) else re.fullmatch(r'/item/(\d+)\.html',path) if dominio_valido(url,ALI) else None)
    return match and match.groups()


def preco_texto(texto):
    if texto is None:
        return None
    t = str(texto).strip()
    if not t:
        return None
    m = re.search(r'R\$\s*([\d.]+(?:,\d{1,2})?)', t, re.I) or re.search(r'BRL\s*([\d.]+(?:,\d{1,2})?)', t, re.I)
    if m:
        raw = m.group(1)
    elif re.fullmatch(r'\d+(?:[.,]\d{1,2})?', t):
        raw = t
    else:
        return None
    if ',' in raw:
        raw = raw.replace('.', '').replace(',', '.')
    elif re.fullmatch(r'\d{1,3}(?:\.\d{3})+', raw):
        raw = raw.replace('.', '')
    try:
        return Decimal(raw)
    except Exception:
        return None


def preco_jsonld(meta):
    pilha = list((meta or {}).get('jsonLd') or [])
    while pilha:
        item = pilha.pop()
        if isinstance(item, list):
            pilha.extend(item)
            continue
        if not isinstance(item, dict):
            continue
        ofertas = item.get('offers')
        if isinstance(ofertas, list):
            ofertas = ofertas[0] if ofertas else None
        if isinstance(ofertas, dict):
            moeda = str(ofertas.get('priceCurrency') or '').upper()
            if moeda in ('', 'BRL'):
                for chave in ('price', 'lowPrice'):
                    valor = preco_texto(ofertas.get(chave))
                    if valor is not None:
                        return valor
        for valor in item.values():
            if isinstance(valor, (dict, list)):
                pilha.append(valor)
    return None


def destaque_generico(loja, pagina, link, config):
    """Lê imagem, título e preço expostos na página de outras lojas."""
    seletores = {
        'meta_imagem':{'selector':'meta[property="og:image"], meta[name="twitter:image"], meta[itemprop="image"]','attr':'content'},
        'precos_meta':{'selector':'meta[property="product:price:amount"], meta[property="og:price:amount"], meta[itemprop="price"]','attr':'content','all':True},
        'precos':{'selector':'[itemprop="price"], [class*="price-current"], [class*="product-price"], [class*="ProductPrice"], .poly-price__current .andes-money-amount','all':True},
    }
    d = ler_pagina(pagina, config, seletores)
    if d.get('statusCode') != 200:
        return
    final = d.get('finalUrl') or pagina or link
    if not dominio_valido(final, loja) and not dominio_valido(pagina or '', loja):
        return
    meta = d.get('metadata') or {}
    og = meta.get('openGraph') or {}
    tw = meta.get('twitter') or {}
    extra = d.get('extracted') or {}

    def primeiro(valor):
        if isinstance(valor, list):
            return valor[0] if valor else ''
        return valor or ''

    titulo = og.get('title') or tw.get('title') or meta.get('title') or ''
    imagem = primeiro(extra.get('meta_imagem')) or og.get('image') or tw.get('image') or ''
    if isinstance(imagem, list):
        imagem = imagem[0] if imagem else ''
    if isinstance(imagem, dict):
        imagem = imagem.get('content') or imagem.get('url') or ''
    if isinstance(imagem, str):
        imagem = imagem.strip()
        if imagem.startswith('//'):
            imagem = 'https:' + imagem
        elif imagem and not imagem.startswith('http'):
            imagem = urljoin(final, imagem)
    else:
        imagem = ''
    preco = None
    for valor in [*(extra.get('precos_meta') or []), *(extra.get('precos') or [])]:
        if isinstance(valor, dict):
            valor = valor.get('content') or valor.get('text') or ''
        preco = preco_texto(valor)
        if preco is not None:
            break
    if preco is None:
        preco = preco_jsonld(meta)
    return {'valor':preco, 'foto':imagem, 'titulo':titulo, 'pagina':pagina}


def anuncio_exato(link, config):
    """Página do anúncio indicado por um link curto. Nunca aproveita o link de outro afiliado."""
    if dominio_valido(link,ML):
        if codigos_ml(link):
            wid = codigo_ml(link)
            limpa = link.split('?')[0].split('#')[0]
            return limpa+('#wid='+wid if wid and codigo_ml(limpa) != wid else '')
        d = destaque_ml(link,'',config)
        return d['pagina'] if d else ''
    for _ in range(4):
        loja = next((l for l in (SHOPEE,ALI) if dominio_valido(link,l)),None)
        if not loja:
            return ''
        ids = ids_loja(link)
        if ids:
            return 'https://shopee.com.br/product/'+'/'.join(ids) if loja == SHOPEE else link.split('?')[0].split('#')[0]
        link = redirecionamento(link)
    return ''


def redirecionamento(url):
    try:
        consultar(url,pagina=True)
    except HTTPError as e:
        if e.code in (301,302,303,307,308):
            return re.sub(r'(%20|\s).*$','',(e.headers.get('Location') or '').strip())
        raise
    return ''


def normal(texto):
    ascii_text = unicodedata.normalize('NFKD', texto).encode('ascii','ignore').decode()
    return ' '.join(re.findall('[a-z0-9]+', ascii_text.lower()))


def graphql_shopee(query, variables, config):
    app, secret = config['SHOPEE_APP_ID'], config['SHOPEE_APP_SECRET']
    body = json.dumps({'query':query, 'variables':variables},separators=(',',':')).encode()
    ts = str(int(time.time()))
    assinatura = hashlib.sha256((app+ts).encode()+body+secret.encode()).hexdigest()
    auth = f'SHA256 Credential={app}, Timestamp={ts}, Signature={assinatura}'
    result = consultar('https://open-api.affiliate.shopee.com.br/graphql', body,
                       {'Content-Type':'application/json','Authorization':auth})
    return result['data']


def api_ali(method, payload, config):
    params = {'method':method,'app_key':config['ALIEXPRESS_APP_KEY'],
              'sign_method':'sha256','timestamp':str(int(time.time()*1000)), 'format':'json',
              'tracking_id':config['ALIEXPRESS_TRACKING_ID'],**payload}
    message = ''.join(k+params[k] for k in sorted(params))
    params['sign'] = hmac.new(config['ALIEXPRESS_APP_SECRET'].encode(),message.encode(),
                              hashlib.sha256).hexdigest().upper()
    response = consultar('https://api-sg.aliexpress.com/sync',urlencode(params).encode())
    return response[method.replace('.', '_')+'_response']['resp_result']['result']


def converter(oferta, config):
    loja, url = oferta['Loja'], oferta['Página da loja']
    if not dominio_valido(url, loja):
        return ''
    if loja == SHOPEE and config.get('SHOPEE_APP_ID'):
        mutation = """mutation Link($url:String!){
            generateShortLink(input:{originUrl:$url}){shortLink}}"""
        link = graphql_shopee(mutation, {'url':url}, config)['generateShortLink']['shortLink']
    elif loja == ALI and config.get('ALIEXPRESS_APP_KEY'):
        result = api_ali('aliexpress.affiliate.link.generate', {
            'promotion_link_type':'0', 'source_values':url
        }, config)
        link = result['promotion_links']['promotion_link'][0]['promotion_link']
    else:
        return ''
    return link if link and dominio_valido(link, loja) and link != url else ''


def conferir_link(loja, pagina, link, config):
    """Abre o link e devolve o motivo da recusa, a foto e o preço do anúncio (em reais)."""
    if loja != ML:
        if link == pagina or not dominio_valido(link,loja):
            return 'Use o link gerado na sua conta de afiliado.', '', None
        if not (ids_loja(pagina) and ids_loja(anuncio_exato(link,config)) == ids_loja(pagina)):
            return 'O link não abre o anúncio desta linha.', '', None
        try:
            d = destaque_generico(loja, pagina, link, config)
        except Exception:
            d = None
        if not d:
            return '', '', None
        return '', d.get('foto') or '', d.get('valor')
    destaque = destaque_ml(link,pagina,config)
    if not destaque:
        return 'O link não abre o anúncio desta linha.', '', None
    if destaque['etiqueta'] != ETIQUETA_ML:
        return 'A etiqueta do link não é '+ETIQUETA_ML+'.', '', None
    return '', destaque['foto'], destaque.get('valor')
