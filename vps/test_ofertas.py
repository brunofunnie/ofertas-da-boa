import json
import unittest
from decimal import Decimal
from unittest.mock import patch
import ofertas


class Ofertas(unittest.TestCase):
    pagina = 'https://produto.mercadolivre.com.br/MLB-123456-produto'
    link = 'https://meli.la/abc'

    def test_codigo(self):
        self.assertEqual(ofertas.codigo_ml(self.pagina),'MLB123456')
        self.assertEqual(ofertas.codigo_ml('https://www.mercadolivre.com.br/x/p/MLB1#wid=MLB22'),'MLB22')
        self.assertEqual(ofertas.codigo_ml(self.link),'')

    @patch('ofertas.consultar')
    def test_helper(self, api):
        config = {'EVERYTHING_HELPER_MCP_URL':'https://helper.test/mcp','EVERYTHING_HELPER_MCP_TOKEN':'test'}
        fim = '#c_id=/home/card-featured/element'

        def pagina(titulo='Máquina X', url=self.pagina+fim, preco='R$1.029,98', resumo='R$ 1.029,98',
                   final='https://www.mercadolivre.com.br/social/loja', erro=False):
            d = dict(statusCode=200,finalUrl=final,
                     content=dict(excerpt=f'Olha o que eu encontrei! Máquina X - {resumo} no Mercado Livre.'),
                     extracted=dict(titulos=[titulo,'Outro'],links=[url,'x'],precos=[preco,'R$5']))
            return {'result':dict(isError=erro,content=[dict(text=json.dumps(d))])}
        capa = 'https://http2.mlstatic.com/D_NQ_NP_7-MLB8_102025-P.webp'
        for cartao, esperada in [('D_Q_NP_2X_7-MLB8_102025-V-x','D_NQ_NP_2X_7-MLB8_102025-F'),('D_Q_NP_2X_9-MLB9_102025-V','')]:
            r = pagina()
            d = json.loads(r['result']['content'][0]['text'])
            d['metadata'] = dict(openGraph=dict(image=capa))
            d['extracted']['fotos'] = [f'https://http2.mlstatic.com/{cartao}.webp']
            r['result']['content'][0]['text'] = json.dumps(d)
            api.side_effect=[r]
            self.assertEqual(ofertas.destaque_ml(self.link,self.pagina,config)['foto'],
                             esperada and f'https://http2.mlstatic.com/{esperada}.webp')
        api.side_effect=[pagina()]
        self.assertEqual(ofertas.destaque_ml(self.link,self.pagina,config),
                         dict(valor=Decimal('1029.98'),foto='',titulo='Máquina X',pagina=self.pagina,etiqueta=''))
        self.assertEqual(json.loads(api.call_args.args[1])['params']['arguments']['url'],self.link)
        for bad in [dict(titulo='Outro'),dict(url='https://produto.mercadolivre.com.br/MLB-999-x'+fim),
                    dict(url=self.pagina),dict(preco='R$5'),dict(resumo='R$ 5'),
                    dict(final='https://www.mercadolivre.com.br.example.com/')]:
            api.side_effect=[pagina(**bad)]
            self.assertIsNone(ofertas.destaque_ml(self.link,self.pagina,config),bad)
        api.side_effect=[pagina(erro=True)]
        with self.assertRaises(RuntimeError):
            ofertas.destaque_ml(self.link,self.pagina,config)

    @patch('ofertas.ler_pagina')
    def test_destaque_generico(self, ler):
        ler.return_value = dict(statusCode=200, finalUrl='https://pt.aliexpress.com/item/1.html',
            metadata=dict(openGraph=dict(image='//ae-pic-a1.aliexpress-media.com/kf/a.jpg', title='Produto X'),
                          jsonLd=[dict(offers=dict(price='12.34', priceCurrency='BRL'))]),
            extracted=dict(precos_meta=['R$ 1.234,56'], precos=[]))
        d = ofertas.destaque_generico(ofertas.ALI, 'https://www.aliexpress.com/item/1.html', 'https://s.click/x', {})
        self.assertEqual(d['foto'], 'https://ae-pic-a1.aliexpress-media.com/kf/a.jpg')
        self.assertEqual(d['valor'], Decimal('1234.56'))
        self.assertEqual(d['titulo'], 'Produto X')
        ler.return_value['extracted']['precos_meta'] = []
        d = ofertas.destaque_generico(ofertas.ALI, 'https://www.aliexpress.com/item/1.html', 'https://s.click/x', {})
        self.assertEqual(d['valor'], Decimal('12.34'))

    @patch('ofertas.ler_pagina')
    def test_anuncio_exato(self, ler):
        base = 'https://www.mercadolivre.com.br/'
        ler.return_value = dict(statusCode=200,finalUrl=base+'gz/account-verification?go='
            'https%3A%2F%2Fwww.mercadolivre.com.br%2Fup%2FMLBU9%3Fpdp_filters%3Ditem_id%253AMLB77%26matt_tool%3D1&tid=x')
        achado = ofertas.anuncio_exato(self.link,{})
        self.assertEqual(achado,base+'up/MLBU9#wid=MLB77')
        self.assertIsNone(ofertas.destaque_ml(self.link,self.pagina,{}))
        ler.return_value = dict(statusCode=200,finalUrl=base+'gz/account-verification?go=https://example.com/MLB-1')
        self.assertFalse(ofertas.anuncio_exato(self.link,{}))
        ler.return_value = dict(statusCode=200,finalUrl=base+'social/x/lists',content={},extracted=dict(
            titulos=['Blusa'],links=['https://produto.mercadolivre.com.br/MLB-4-blusa'],precos=['R$5']))
        self.assertFalse(ofertas.anuncio_exato(self.link,{}))
        with patch('ofertas.redirecionamento',return_value='https://shopee.com.br/Kit-X-i.1.2?utm=outro'):
            self.assertEqual(ofertas.anuncio_exato('https://s.shopee.com.br/a',{}),
                             'https://shopee.com.br/product/1/2')
        self.assertFalse(ofertas.anuncio_exato('https://example.com/a',{}))
        for link, esperado in [('https://shopee.com.br/opaanlp/11/22?utm_source=outro','https://shopee.com.br/product/11/22'),
                               (base+'x/p/MLB5?matt_tool=1#a=b&wid=MLB6',base+'x/p/MLB5#wid=MLB6')]:
            self.assertEqual(ofertas.anuncio_exato(link,{}),esperado)

    def test_mesmo_catalogo(self):
        a, b = ('https://www.mercadolivre.com.br/x/p/MLB1#wid=MLB'+n for n in '23')
        self.assertEqual(ofertas.codigos_ml(a) & ofertas.codigos_ml(b),{'/p/MLB1'})

    def test_conferir_link(self):
        def conferir(loja, pagina, link='https://meli.la/a'):
            return ofertas.conferir_link(loja,pagina,link,{})
        with patch('ofertas.destaque_ml') as destaque:
            destaque.return_value = {'etiqueta':'ofertasdaboa','foto':'f','valor':Decimal('12.34')}
            self.assertEqual(conferir(ofertas.ML,self.pagina),('','f',Decimal('12.34')))
            destaque.return_value = {'etiqueta':'outra','foto':'f'}
            self.assertIn('etiqueta',conferir(ofertas.ML,self.pagina)[0])
            destaque.return_value = None
            self.assertIn('não abre',conferir(ofertas.ML,self.pagina)[0])
        curto, pagina = 'https://s.shopee.com.br/z', 'https://shopee.com.br/product/1/2'
        for destino, motivo in [('https://shopee.com.br/Kit-X-i.1.2?utm=a',''),('https://shopee.com.br/x-i.1.3','não abre'),
                                ('https://example.com/','não abre')]:
            with patch('ofertas.redirecionamento',return_value=destino):
                resultado = conferir(ofertas.SHOPEE,pagina,curto)[0]
                self.assertIn(motivo,resultado) if motivo else self.assertEqual(resultado,'')
        self.assertIn('sua conta',conferir(ofertas.SHOPEE,pagina,pagina)[0])
        self.assertIn('sua conta',conferir(ofertas.SHOPEE,pagina,'https://example.com/x')[0])

    def test_preco(self):
        import coleta
        item = {'id':2,'loja':ofertas.ML,'pagina':self.pagina,'link':self.link}
        with patch('ofertas.conferir_link',return_value=('','f',Decimal('12.345'))):
            self.assertEqual(coleta.conferir(item)['preco'],1235)
        with patch('ofertas.conferir_link',return_value=('','f',Decimal('33.99'))):
            r = coleta.atualizar_preco(item)
            self.assertEqual((r['acao'],r['preco']),('preco',3399))
        with patch('ofertas.conferir_link',return_value=('ruim','',None)):
            self.assertIsNone(coleta.atualizar_preco(item)['preco'])

    def test_falha_temporaria(self):
        import coleta
        item = {'id':1,'loja':ofertas.ML,'pagina':self.pagina,'link':self.link}
        with patch('ofertas.destaque_ml',side_effect=RuntimeError), patch('builtins.print'):
            for _ in range(coleta.TENTATIVAS-1):
                self.assertIsNone(coleta.conferir(item))
            self.assertIn('mais tarde',coleta.conferir(item)['motivo'])
        self.assertFalse(coleta.falhas)

    def test_leitura_do_catalogo(self):
        import coleta
        pagina = ''.join(f'<a href="/go/{n}"><h3>P #{n}</h3></a>' for n in (9,8,3,7,6,5,4,2))
        for ultimo, origens, esperados, cursor in [(5,{'Barone #7'},[6,3,8,9],9),(9,set(),[],9),(99,set(),[6,7,3,8,9],9),
                                                   (2,set(),[4,5,6,7,3],3)]:
            with patch('ofertas.consultar',return_value=pagina), patch.object(coleta,'anuncio_barone',return_value=''), \
                 patch.object(coleta,'site') as site:
                coleta.coletar_barone(ultimo,origens)
            envios = [c.args[0] for c in site.call_args_list]
            self.assertEqual([e['origem'] for e in envios[:-1]],[f'Barone #{n}' for n in esperados])
            self.assertEqual(envios[-1]['ultimo'],cursor)

    def test_catalogo(self):
        import coleta
        pagina = '<a href="/go/1" x><h3>Grupo</h3></a><a href="/go/2" x><h3 c>Serra &amp; Cia #17</h3></a>'
        self.assertEqual(coleta.itens_barone(pagina),{17:('Serra & Cia','/go/2')})
