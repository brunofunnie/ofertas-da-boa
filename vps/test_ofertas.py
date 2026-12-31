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
    def test_anuncio_exato(self, ler):
        base = 'https://www.mercadolivre.com.br/'
        ler.return_value = dict(statusCode=200,finalUrl=base+'gz/account-verification?go='
            'https%3A%2F%2Fwww.mercadolivre.com.br%2Fup%2FMLBU9%3Fpdp_filters%3Ditem_id%253AMLB77%26matt_tool%3D1&tid=x')
        achado = ofertas.anuncio_exato(self.link,{})
        self.assertEqual(achado['Página da loja'],base+'up/MLBU9#wid=MLB77')
        self.assertIsNone(ofertas.destaque_ml(self.link,self.pagina,{}))
        ler.return_value = dict(statusCode=200,finalUrl=base+'gz/account-verification?go=https://example.com/MLB-1')
        self.assertIsNone(ofertas.anuncio_exato(self.link,{}))
        ler.return_value = dict(statusCode=200,finalUrl=base+'social/x/lists',content={},extracted=dict(
            titulos=['Blusa'],links=['https://produto.mercadolivre.com.br/MLB-4-blusa'],precos=['R$5']))
        self.assertIsNone(ofertas.anuncio_exato(self.link,{}))
        with patch('ofertas.redirecionamento',return_value='https://shopee.com.br/Kit-X-i.1.2?utm=outro'):
            self.assertEqual(ofertas.anuncio_exato('https://s.shopee.com.br/a',{})['Página da loja'],
                             'https://shopee.com.br/Kit-X-i.1.2')
        self.assertIsNone(ofertas.anuncio_exato('https://example.com/a',{}))
        for link, esperado in [('https://shopee.com.br/opaanlp/11/22?utm_source=outro','https://shopee.com.br/product/11/22'),
                               (base+'x/p/MLB5?matt_tool=1#a=b&wid=MLB6',base+'x/p/MLB5#wid=MLB6')]:
            self.assertEqual(ofertas.anuncio_exato(link,{})['Página da loja'],esperado)

    def test_mesmo_catalogo(self):
        a, b = ('https://www.mercadolivre.com.br/x/p/MLB1#wid=MLB'+n for n in '23')
        self.assertEqual(ofertas.codigos_ml(a) & ofertas.codigos_ml(b),{'/p/MLB1'})

    def test_link_por_linha(self):
        def oferta(i, colado, **extra):
            return {'id':i,'Loja':ofertas.ML,'Página da loja':f'https://produto.mercadolivre.com.br/MLB-{i}-x','Resultado':'',
                    'Link de afiliado próprio':'','Selecionar':True,'Anúncio pausado':False,ofertas.COLAR:colado,**extra}
        aviso = '⚠️ Este produto não cumpre com os requisitos do Programa.'
        linhas = {o['id']:o for o in [oferta(1,'https://meli.la/a'),oferta(2,aviso),oferta(3,'pausado'),
            oferta(4,'https://meli.la/troca'),oferta(5,'https://meli.la/a'),oferta(6,'https://example.com/x'),
            oferta(7,''),oferta(8,'https://meli.la/fora'),oferta(9,'https://meli.la/etiqueta'),
            oferta(10,'https://s.shopee.com.br/z',Loja=ofertas.SHOPEE)]}
        def tabela(t, row, data=None):
            if data is not None:
                linhas[row] = {**linhas[row],**data}
            return linhas[row]
        def destaque(link, pagina, config):
            if link.endswith('fora'):
                raise RuntimeError
            return None if link.endswith('troca') else {'etiqueta':'outra' if link.endswith('etiqueta') else 'ofertasdaboa'}
        with patch('ofertas.destaque_ml',side_effect=destaque) as aberto:
            self.assertEqual(ofertas.importar_links(lambda t: list(linhas.values()),tabela,{}),2)
            self.assertEqual((linhas[1]['Link de afiliado próprio'],linhas[1][ofertas.COLAR]),('https://meli.la/a',''))
            self.assertEqual((linhas[2]['Resultado'],linhas[2]['Selecionar'],linhas[2]['Anúncio pausado']),(ofertas.FORA,False,True))
            self.assertEqual(linhas[3]['Resultado'],'Anúncio pausado no Mercado Livre.')
            for i, motivo in {4:'não abre o anúncio',5:'já está em outra',6:'meli.la',9:'etiqueta'}.items():
                self.assertIn(motivo,linhas[i]['Resultado'])
                self.assertFalse(linhas[i]['Link de afiliado próprio'])
            self.assertEqual((linhas[8]['Resultado'],linhas[8][ofertas.COLAR]),('','https://meli.la/fora'))
            self.assertEqual(linhas[10]['Link de afiliado próprio'],'https://s.shopee.com.br/z')
            aberto.reset_mock()
            ofertas.importar_links(lambda t: list(linhas.values()),tabela,{})
            self.assertEqual([c.args[0] for c in aberto.call_args_list],['https://meli.la/fora'])

    def test_catalogo(self):
        import coleta
        pagina = '<a href="/go/1" x><h3>Grupo</h3></a><a href="/go/2" x><h3 c>Serra &amp; Cia #17</h3></a>'
        self.assertEqual(coleta.itens_barone(pagina),{17:('Serra & Cia','/go/2')})
