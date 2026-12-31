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
                         dict(valor=Decimal('1029.98'),foto='',titulo='Máquina X',pagina=self.pagina))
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

    def test_mesmo_catalogo(self):
        a, b = ('https://www.mercadolivre.com.br/x/p/MLB1#wid=MLB'+n for n in '23')
        self.assertEqual(ofertas.codigos_ml(a) & ofertas.codigos_ml(b),{'/p/MLB1'})

    def test_lotes_so_com_escolhidos(self):
        def oferta(i, **extra):
            return {'id':i,'Loja':ofertas.ML,'Produto':'X','Página da loja':f'https://produto.mercadolivre.com.br/MLB-{i}-x',
                    'Link de afiliado próprio':'','Selecionar':False,'Origem':'Busca',**extra}
        linhas = [oferta(1),oferta(2,Selecionar=True)]+[oferta(i,Origem=ofertas.EXATO) for i in range(3,30)]
        criados = []
        ofertas.lotes_mercado_livre(lambda t: linhas if t == ofertas.OFERTAS else [],
                                    lambda t, data=None: criados.append(data),'chave')
        self.assertEqual([len(l['URLs originais'].splitlines()) for l in criados],[25,3])
        self.assertNotIn('MLB-1-x',criados[0]['URLs originais'])

    def test_catalogo(self):
        import coleta
        pagina = '<a href="/go/1" x><h3>Grupo</h3></a><a href="/go/2" x><h3 c>Serra &amp; Cia #17</h3></a>'
        self.assertEqual(coleta.itens_barone(pagina),{17:('Serra & Cia','/go/2')})
