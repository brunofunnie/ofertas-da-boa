import json
import unittest
from unittest.mock import patch
import precos
import ofertas


class Precos(unittest.TestCase):
    alvo = {'loja':ofertas.ML,'pagina':'https://produto.mercadolivre.com.br/MLB-123456-produto'}
    config = {'MELI_ACCESS_TOKEN':'test'}
    item = dict(id='MLB123456',status='active',currency_id='BRL')

    @patch('ofertas.consultar')
    def test_ml(self, api):
        api.side_effect=[self.item,dict(amount='39.90',currency_id='BRL')]
        self.assertEqual(precos.consultar(self.alvo,self.config)['centavos'],3990)
        api.side_effect=[self.item|dict(status='paused')]
        self.assertTrue(precos.consultar(self.alvo,self.config)['inativo'])
        for bad in [dict(id='MLB9'),dict(variations=[1]),dict(currency_id='USD')]:
            api.side_effect=[self.item|bad]
            self.assertIsNone(precos.consultar(self.alvo,self.config))

    def test_sem_credenciais(self):
        self.assertIsNone(precos.consultar(self.alvo,{}))
        self.assertIsNone(precos.consultar(self.alvo|dict(pagina='https://meli.la/abc'),self.config))

    @patch('ofertas.consultar')
    def test_helper(self, api):
        config = {'EVERYTHING_HELPER_MCP_URL':'https://helper.test/mcp','EVERYTHING_HELPER_MCP_TOKEN':'test'}
        alvo = self.alvo|dict(link='https://meli.la/abc')
        fim = '#c_id=/home/card-featured/element'

        def pagina(titulo='Máquina X', url=self.alvo['pagina']+fim, preco='R$1.029,98', resumo='R$ 1.029,98',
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
            self.assertEqual(ofertas.destaque_ml(alvo['link'],'MLB123456',config)['foto'],
                             esperada and f'https://http2.mlstatic.com/{esperada}.webp')
        api.side_effect=[pagina()]
        self.assertEqual(precos.consultar(alvo,config),dict(centavos=102998,minimo=False))
        self.assertEqual(json.loads(api.call_args.args[1])['params']['arguments']['url'],alvo['link'])
        for bad in [dict(titulo='Outro'),dict(url='https://produto.mercadolivre.com.br/MLB-999-x'+fim),
                    dict(url=self.alvo['pagina']),dict(preco='R$5'),dict(resumo='R$ 5'),
                    dict(final='https://www.mercadolivre.com.br.example.com/')]:
            api.side_effect=[pagina(**bad)]
            self.assertIsNone(precos.consultar(alvo,config),bad)
        api.side_effect=[pagina(erro=True)]
        with self.assertRaises(RuntimeError):
            precos.consultar(alvo,config)
        api.reset_mock()
        self.assertIsNone(precos.consultar(alvo|dict(pagina=alvo['link']),config))
        self.assertIsNone(precos.consultar(alvo|dict(link='https://example.com/a'),config))
        api.assert_not_called()

    @patch('ofertas.graphql_shopee')
    def test_shopee(self, api):
        api.return_value={'productOfferV2':{'nodes':[dict(shopId=12,itemId=34,priceMin='12.10',priceMax='18')]}}
        alvo = dict(loja=ofertas.SHOPEE,pagina='https://shopee.com.br/produto-i.12.34')
        self.assertEqual(precos.consultar(alvo,{'SHOPEE_APP_ID':'test'}),dict(centavos=1210,minimo=True))

    @patch('ofertas.api_ali')
    def test_ali(self, api):
        api.return_value={'products':{'product':[dict(product_id=55,target_sale_price_currency='BRL',target_sale_price='13')]}}
        alvo = dict(loja=ofertas.ALI,pagina='https://pt.aliexpress.com/item/55.html')
        self.assertEqual(precos.consultar(alvo,{'ALIEXPRESS_APP_KEY':'test'}),dict(centavos=1300,minimo=True))
