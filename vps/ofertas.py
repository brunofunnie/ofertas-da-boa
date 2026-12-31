"""Pesquisa de candidatos e comparação. A escolha comercial é sempre do operador."""
import hashlib
import hmac
import json
import re
import time
import unicodedata
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, urlencode, urlsplit, unquote
from urllib.request import HTTPRedirectHandler, Request, build_opener

ML, SHOPEE, ALI = 'Mercado Livre', 'Shopee', 'AliExpress'
LOJAS = {ML: ('mercadolivre.com.br','mercadolivre.com','meli.la'),
         SHOPEE: ('shopee.com.br','shope.ee'), ALI: ('aliexpress.com','aliexpress.us')}
OFERTAS = 596
EXATO = 'Anúncio exato'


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
    return {'valor':valores[0],'foto':foto or '','titulo':titulo,'pagina':limpa}


def anuncio_exato(link, config):
    """Encontra o anúncio indicado por um link curto. Nunca aproveita o link de outro afiliado."""
    host = urlsplit(link).hostname or ''
    if host == 'meli.la' or host.endswith(('mercadolivre.com','mercadolivre.com.br')):
        d = destaque_ml(link,'',config) if dominio_valido(link,ML) else None
        return d and {'Loja':ML,'Anúncio':d['titulo'],'Página da loja':d['pagina'],
                      'Preço R$':str(d['valor']) if d['valor'] else None,'Origem':EXATO}
    for _ in range(4):
        loja = next((l for l in (SHOPEE,ALI) if dominio_valido(link,l)),None)
        if not loja:
            return
        limpa = link.split('?')[0].split('#')[0]
        path = unquote(urlsplit(limpa).path)
        if re.search(r'-i\.\d+\.\d+$' if loja == SHOPEE else r'^/item/\d+\.html$',path):
            titulo = re.sub(r'-i\.\d+\.\d+$','',path).strip('/').replace('-',' ') if loja == SHOPEE else ''
            return {'Loja':loja,'Anúncio':titulo,'Página da loja':limpa,'Preço R$':None,'Origem':EXATO}
        link = redirecionamento(link)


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


def buscas(nome):
    slug = normal(nome).replace(' ', '-')
    return {ML: 'https://lista.mercadolivre.com.br/'+slug,
            SHOPEE: 'https://shopee.com.br/search?keyword='+quote(nome, safe=''),
            ALI: 'https://pt.aliexpress.com/w/wholesale-'+slug+'.html'}


def candidato(loja, titulo, url, preco, origem, afiliado=''):
    if not titulo or not dominio_valido(url, loja):
        return None
    try:
        valor = Decimal(str(preco))
        preco = str(valor.quantize(Decimal('0.01'))) if valor.is_finite() and valor > 0 else None
    except InvalidOperation:
        preco = None
    return {'Loja':loja, 'Anúncio':titulo, 'Página da loja':url, 'Preço R$':preco,
            'Origem':origem, 'Link de afiliado próprio':afiliado if afiliado and afiliado != url
            and dominio_valido(afiliado, loja) else ''}


def graphql_shopee(query, variables, config):
    app, secret = config['SHOPEE_APP_ID'], config['SHOPEE_APP_SECRET']
    body = json.dumps({'query':query, 'variables':variables},separators=(',',':')).encode()
    ts = str(int(time.time()))
    assinatura = hashlib.sha256((app+ts).encode()+body+secret.encode()).hexdigest()
    auth = f'SHA256 Credential={app}, Timestamp={ts}, Signature={assinatura}'
    result = consultar('https://open-api.affiliate.shopee.com.br/graphql', body,
                       {'Content-Type':'application/json','Authorization':auth})
    return result['data']


def shopee(nome, config):
    query = """query Ofertas($q:String!){productOfferV2(keyword:$q,page:1,limit:15){
      nodes{productName productLink offerLink priceMin}}}"""
    result = graphql_shopee(query, {'q':nome}, config)
    for item in result['productOfferV2']['nodes']:
        yield candidato(SHOPEE,item['productName'],item['productLink'],item.get('priceMin'),
                        'Shopee Afiliados',item.get('offerLink'))


def api_ali(method, payload, config):
    params = {'method':method,'app_key':config['ALIEXPRESS_APP_KEY'],
              'sign_method':'sha256','timestamp':str(int(time.time()*1000)), 'format':'json',
              'tracking_id':config['ALIEXPRESS_TRACKING_ID'],**payload}
    message = ''.join(k+params[k] for k in sorted(params))
    params['sign'] = hmac.new(config['ALIEXPRESS_APP_SECRET'].encode(),message.encode(),
                              hashlib.sha256).hexdigest().upper()
    response = consultar('https://api-sg.aliexpress.com/sync',urlencode(params).encode())
    return response[method.replace('.', '_')+'_response']['resp_result']['result']


def aliexpress(nome, config):
    result = api_ali('aliexpress.affiliate.product.query', {
        'keywords':nome, 'target_currency':'BRL','target_language':'PT',
        'ship_to_country':'BR','page_size':'20'
    }, config)
    for item in result.get('products',{}).get('product',[]):
        preco = item.get('target_sale_price') if item.get('target_sale_price_currency') == 'BRL' else None
        yield candidato(ALI,item['product_title'],item['product_detail_url'],preco,
                        'AliExpress Portals',item.get('promotion_link'))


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


def ali_publico(url):
    pagina = consultar(url,pagina=True)
    match = re.search(r'"itemList"\s*:\s*\{\s*"content"\s*:\s*\[',pagina)
    if not match:
        return
    items,_ = json.JSONDecoder().raw_decode(pagina,match.end()-1)
    for item in items:
        pid = str(item.get('productId',''))
        preco = item.get('prices',{}).get('salePrice',{})
        if pid.isdigit() and preco.get('currencyCode') == 'BRL':
            yield candidato(ALI,item.get('title',{}).get('displayTitle'),
                            f'https://pt.aliexpress.com/item/{pid}.html',preco.get('minPrice'),
                            'AliExpress público · a partir de')


def mercadolivre(nome,config):
    headers = {'Authorization':'Bearer '+config['MELI_ACCESS_TOKEN']}
    base = 'https://api.mercadolibre.com/products/'
    dados = consultar(base+'search?site_id=MLB&status=active&q='+quote(nome),headers=headers)
    for item in dados['results'][:3]:
        produto = consultar(base+item['id'],headers=headers)
        oferta = produto.get('buy_box_winner') or {}
        preco = oferta.get('price') if oferta.get('currency_id') == 'BRL' else None
        yield candidato(ML,produto['name'],produto.get('permalink') or
                        'https://www.mercadolivre.com.br/p/'+item['id'],preco,'Catálogo Mercado Livre')


def indexados(nome,loja,config):
    # Aceita somente URLs de anúncios citados pelo buscador. Nunca usa preços gerados pela IA.
    host = 'produto.mercadolivre.com.br' if loja == ML else 'shopee.com.br'
    prompt = f'Pesquise site:{host} {nome}. Cite 3 páginas individuais do produto exato. Exclua buscas e categorias.'
    body = {'contents':[{'parts':[{'text':prompt}]}],'tools':[{'google_search':{}}]}
    url = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent'
    data = consultar(url,json.dumps(body).encode(),{'x-goog-api-key':config['GEMINI_API_KEY'],
                                                     'Content-Type':'application/json'})
    refs = data['candidates'][0].get('groundingMetadata',{}).get('groundingChunks',[])
    for ref in refs[:4]:
        link = ref.get('web',{}).get('uri','')
        if link.startswith('https://vertexaisearch.cloud.google.com/grounding-api-redirect/'):
            try:
                consultar(link,pagina=True)
                continue
            except HTTPError as e:
                if e.code not in (301,302,303,307,308):
                    continue
                link = e.headers.get('Location','')
        link = link.split('?')[0].split('#')[0]
        if not dominio_valido(link,loja):
            continue
        path = unquote(urlsplit(link).path)
        if loja == ML and not re.search(r'/MLB-\d+',path):
            continue
        if loja == SHOPEE and not re.search(r'-i\.\d+\.\d+$',path):
            continue
        titulo = re.sub(r'(^/MLB-\d+-|_JM$|-i\.\d+\.\d+$)','',path).strip('/-').replace('-',' ')
        yield candidato(loja,titulo,link,None,'Busca pública · conferir preço')


def escolher(nome, candidatos):
    tokens = set(normal(nome).split()) - {'de','do','da','e','para','com'}
    modelos = {t for t in tokens if any(c.isdigit() for c in t)}
    validos = []
    for item in candidatos:
        if not item:
            continue
        palavras = set(normal(item['Anúncio']).split())
        if not modelos <= palavras or not tokens:
            continue
        if (palavras-tokens) & {'capa','case','bolsa','reposicao','estojo','suporte'}:
            continue
        score = len(tokens & palavras)/len(tokens)
        if score >= 0.8:
            validos.append((score,item))
    return max(validos,key=lambda x:x[0])[1] if validos else None


def pesquisar(nome, loja, config):
    try:
        if loja == ALI and config.get('ALIEXPRESS_APP_KEY'):
            return escolher(nome,aliexpress(nome,config))
        if loja == SHOPEE and config.get('SHOPEE_APP_ID'):
            return escolher(nome,shopee(nome,config))
        if loja == ML and config.get('MELI_ACCESS_TOKEN'):
            return escolher(nome,mercadolivre(nome,config))
        if loja == ALI:
            return escolher(nome,ali_publico(buscas(nome)[loja]))
        return escolher(nome,indexados(nome,loja,config))
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        print('Consulta indisponível:',loja,type(exc).__name__,flush=True)
        return None


def resumo(itens):
    ordenados = sorted(itens,key=lambda x:Decimal(x['Preço R$'] or 'Infinity'))
    linhas = []
    for x in ordenados:
        if not x.get('Anúncio'):
            continue
        valor = 'R$ '+str(x['Preço R$']).replace('.',',') if x['Preço R$'] else 'preço a conferir'
        linhas.append(f"{x['Loja']} · {valor} · {x['Anúncio'][:85]} ({x['Origem']})")
    if not linhas:
        return 'Sem correspondência confirmada. Use as buscas por loja.'
    return '\n'.join(linhas+['Candidatos sem frete. Confira modelo, variação e condições na loja.'])


LOTES_ML = 597
TAMANHO_LOTE = 25
ETIQUETA_ML = 'ofertasdaboa'
GERADOR_ML = 'https://www.mercadolivre.com.br/afiliados/linkbuilder#hub'


def assinatura_lote(ids, urls, chave):
    dados = json.dumps([ids, urls, ETIQUETA_ML], ensure_ascii=False).encode()
    return hmac.new(chave.encode(), dados, hashlib.sha256).hexdigest()


def preparar_lote(ofertas, chave):
    ids = [item['id'] for item in ofertas]
    urls = '\n'.join(item['Página da loja'] for item in ofertas)
    nomes = '\n'.join(f"{i}. {item['Produto']}" for i, item in enumerate(ofertas, 1))
    return {
        'Lote': 'ML · ' + ', '.join(map(str, ids)),
        'URLs originais': urls, 'Produtos na ordem': nomes,
        'Controle': json.dumps([ids, assinatura_lote(ids, urls, chave)]),
        'Gerador': GERADOR_ML, 'Etiqueta': ETIQUETA_ML,
        'Resultado': 'Aguardando links curtos do gerador oficial.',
    }


def validar_retorno(lote, itens):
    if lote['Etiqueta'] != ETIQUETA_ML:
        raise ValueError('Confira a etiqueta ofertasdaboa.')
    links = (lote['Links curtos'] or '').strip().splitlines()
    links = [link.strip() for link in links]
    if len(links) != len(itens):
        raise ValueError(f'Esperadas {len(itens)} linhas, recebidas {len(links)}. Use PAUSADO na posição de cada anúncio pausado.')
    ativos = [link for link in links if link != 'PAUSADO']
    if any(not re.fullmatch(r'https://meli\.la/[a-zA-Z0-9_-]+', link) for link in ativos):
        raise ValueError('Use um endereço https://meli.la/ ou PAUSADO por linha.')
    if len(set(ativos)) != len(ativos):
        raise ValueError('Há links repetidos. Confira o lote inteiro.')
    updates = []
    for item, link in zip(itens, links):
        if link == 'PAUSADO':
            if item['Link de afiliado próprio']:
                raise ValueError('O anúncio indicado como pausado já possui um link. Confira a posição.')
            if not item.get('Anúncio pausado'):
                updates.append({'id': item['id'], 'Anúncio pausado': True, 'Selecionar': False,
                                'Resultado': 'Anúncio pausado no Mercado Livre.'})
            continue
        if item.get('Anúncio pausado'):
            raise ValueError('Há um link na posição de um anúncio pausado. Confira o lote.')
        if item['Link de afiliado próprio'] and item['Link de afiliado próprio'] != link:
            raise ValueError('Uma oferta já tem outro link. Confira a tabela Ofertas.')
        if not item['Link de afiliado próprio']:
            updates.append({'id': item['id'], 'Link de afiliado próprio': link,
                            'Resultado': 'Link importado · ' + ETIQUETA_ML})
    return updates


def lotes_mercado_livre(listar, tabela, chave):
    ofertas = {o['id']:o for o in listar(OFERTAS) if o['Loja'] == ML}
    pendentes = set()
    for lote in listar(LOTES_ML):
        estado = lote['Resultado'] or ''
        if estado.startswith(('Importado ·', 'Cancelado ·')):
            continue
        try:
            ids, assinatura = json.loads(lote['Controle'] or '[]')
            urls = (lote['URLs originais'] or '').replace('\r\n', '\n')
            if not hmac.compare_digest(assinatura, assinatura_lote(ids, urls, chave)):
                raise ValueError()
            itens = [ofertas[i] for i in ids]
            if [item['Página da loja'] for item in itens] != urls.splitlines():
                raise ValueError()
        except (KeyError, ValueError, TypeError):
            tabela(LOTES_ML, lote['id'], {'Resultado':'Cancelado · lista alterada. Use o novo lote.'})
            continue
        if not lote['Confirmei ordem e etiqueta']:
            if any(o.get('Anúncio pausado') for o in itens) and not lote['Links curtos']:
                tabela(LOTES_ML, lote['id'], {'Resultado':'Cancelado · anúncio pausado. Use o novo lote.'})
                continue
            pendentes.update(ids)
            continue
        pendentes.update(ids)
        try:
            updates = validar_retorno(lote, itens)
            usados = {o['Link de afiliado próprio'] for o in ofertas.values() if o['id'] not in ids}
            if any(u['Link de afiliado próprio'] in usados for u in updates if 'Link de afiliado próprio' in u):
                raise ValueError('Um dos links já pertence a outra oferta.')
            if tabela(LOTES_ML, lote['id']) != lote or any(tabela(OFERTAS, o['id']) != o for o in itens):
                continue
            if updates:
                tabela(OFERTAS, 'batch', {'items':updates})
                for update in updates:
                    ofertas[update['id']].update(update)
            pausados = sum(bool(item.get('Anúncio pausado')) for item in itens)
            resultado = f'Importado · Links: {len(ids)-pausados}. Anúncios pausados: {pausados}. Confira em Ofertas.'
        except ValueError as erro:
            resultado = str(erro)
        tabela(LOTES_ML, lote['id'], {'Resultado':resultado, 'Confirmei ordem e etiqueta':False})

    fila = []
    for item in ofertas.values():
        url = item['Página da loja'] or ''
        if item['id'] in pendentes or item['Link de afiliado próprio'] or item.get('Anúncio pausado'):
            continue
        if not dominio_valido(url, ML) or urlsplit(url).hostname == 'meli.la':
            continue
        if not re.search(r'/MLB[U]?-?\d+', urlsplit(url).path):
            continue
        # Resultado de busca por nome pode ser outro produto. Só entra depois de escolhido.
        if not item['Selecionar'] and item['Origem'] != EXATO:
            continue
        fila.append(item)
    for inicio in range(0, len(fila), TAMANHO_LOTE):
        tabela(LOTES_ML, data=preparar_lote(fila[inicio:inicio+TAMANHO_LOTE], chave))


def sincronizar(produtos, listar, tabela, config):
    lotes_mercado_livre(listar, tabela, config["COLETA_TOKEN"])
    catalogo = {}
    for item in listar(OFERTAS):
        catalogo.setdefault(item['ID produto'],[]).append(item)
    agora = datetime.now(timezone.utc)
    processados = 0
    for p in produtos:
        nome = (p['Produto'] or '').strip()
        if not nome or (p['Status'] or {}).get('id') in (2688,2689,2691):
            continue
        pid = str(p['id'])
        registros = catalogo.get(pid,[])
        itens = [item for item in registros if not item.get('Anúncio pausado')]
        patch = {'Busca '+k:v for k,v in buscas(nome).items()}
        try:
            antigo = agora-datetime.fromisoformat(p['Última pesquisa']) >= timedelta(days=1)
        except (TypeError,ValueError):
            antigo = True
        if any(x['Origem'] == EXATO for x in registros):
            antigo = False
        if processados < 1 and (antigo or p['Pesquisar novamente']):
            for loja in LOJAS:
                if any(x['Loja']==loja and x.get('Anúncio pausado') for x in registros):
                    continue
                atual = next((x for x in itens if x['Loja']==loja),None)
                if atual and (atual['Selecionar'] or atual['Link de afiliado próprio']):
                    continue
                achado = pesquisar(nome,loja,config)
                if not achado:
                    continue
                if atual and atual['Origem'].startswith('Índice') and not achado['Link de afiliado próprio']:
                    continue
                if atual and atual['Preço R$'] and not achado['Preço R$'] and not achado['Link de afiliado próprio']:
                    continue
                registro = {'Produto':nome,'ID produto':pid,'Consulta':agora.isoformat(timespec='minutes'),**achado}
                if atual:
                    registro = {**registro,'Resultado':''}
                    atual.update(tabela(OFERTAS,atual['id'],registro))
                else:
                    itens.append(tabela(OFERTAS,data=registro))
            patch.update({'Última pesquisa':agora.isoformat(timespec='minutes'),'Pesquisar novamente':False})
            processados += 1
        selecionadas = [x for x in itens if x['Selecionar']]
        for oferta in selecionadas:
            link = (oferta['Link de afiliado próprio'] or '').strip()
            falha = 'Conversão indisponível. Confira as credenciais e solicite nova pesquisa.'
            if not link and len(selecionadas)==1 and (oferta['Resultado']!=falha or p['Pesquisar novamente']):
                try:
                    link = converter(oferta, config)
                except (OSError, KeyError, ValueError, IndexError, TypeError):
                    link = ''
                if link and tabela(OFERTAS,oferta['id']) == oferta:
                    tabela(OFERTAS,oferta['id'],{'Link de afiliado próprio':link})
                elif link:
                    continue
            if len(selecionadas)>1:
                msg = 'Selecione somente uma oferta por produto.'
            elif not link and oferta['Loja'] == ML:
                msg = 'Use a tabela Lotes Mercado Livre para importar os links do gerador.'
            elif not link:
                msg = falha
            elif not dominio_valido(link,oferta['Loja']) or link in (p['Referência original'],oferta['Página da loja'],*buscas(nome).values()):
                msg = 'Informe um link de afiliado da loja, diferente da referência e do anúncio.'
            elif p['Link de afiliado próprio'] and link != p['Link de afiliado próprio']:
                msg = 'Já há um link na curadoria. Confira antes de substituir.'
            else:
                patch.update({'Link de afiliado próprio':link,'Loja':oferta['Loja']})
                msg = 'Vinculado à curadoria. Confira antes de aprovar.'
            # Só confirmar vínculo depois que a gravação na curadoria tiver sucesso.
            if 'Loja' in patch and not p.get('Link de afiliado próprio'):
                msg = 'Vinculação em andamento.'
            if oferta['Resultado']!=msg:
                tabela(OFERTAS,oferta['id'],{'Resultado':msg})
        patch['Comparação de ofertas'] = resumo(itens)
        mudancas = {k:v for k,v in patch.items() if p.get(k)!=v}
        if mudancas and tabela(581,p['id']) == p:
            tabela(581,p['id'],mudancas)
    return processados
