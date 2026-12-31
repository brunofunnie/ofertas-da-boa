import unittest
from unittest.mock import patch
import coleta


class TestCuradoria(unittest.TestCase):
    def setUp(self):
        self.p = {'id':9,'Status':{'id':2689},'ID WordPress':'31','Evidências':'fonte',
                  'Link de afiliado próprio':'https://meli.la/teste','Loja':'Mercado Livre',
                  'Categoria':'Casa','Descrição':'Manual','Características':'Manual',
                  'Limitações':'','Pontos positivos':'','Verificar antes de aprovar':''}
        self.i = {'id':3,'ID produto':'9','Selecionar':True,'Anúncio pausado':False,
                  'Link de afiliado próprio':self.p['Link de afiliado próprio'],'Loja':self.p['Loja'],
                  'Página da loja':'https://produto.mercadolivre.com.br/MLB-1234567-teste-_JM'}

    def test_vinculo(self):
        self.assertEqual(coleta.selecionada(self.p,[self.i]),self.i)
        for alteracao in [{'Anúncio pausado':True},{'Selecionar':False},{'ID produto':'10'},
                          {'Link de afiliado próprio':'outro'},{'Página da loja':'https://example.com/x'}]:
            self.assertIsNone(coleta.selecionada(self.p,[self.i|alteracao]))
        self.assertIsNone(coleta.selecionada(self.p,[self.i,self.i]))

    def test_repeticao(self):
        patch_data = coleta.complemento(self.p,self.i,{},dict(Resumo='Teste',Tag='Para trabalhar',Descrição='IA'))
        self.assertNotIn('Descrição',patch_data)
        self.assertNotIn('Características',patch_data)
        self.assertIsNone(coleta.selecionada(self.p|{'Evidências':patch_data['Evidências']},[self.i]))

    def test_midia(self):
        url = 'https://http2.mlstatic.com/foo.webp'
        html = f'<img src="{url}"/></div><div><h3>Produto #123</h3>'
        self.assertEqual(coleta.foto_catalogo('Barone #123',html),[url])
        self.assertFalse(coleta.foto_catalogo('Barone #12',html))
        self.assertFalse(coleta.foto_catalogo('Barone #123',html.replace('mlstatic.com','example.com')))

    def test_foto_do_anuncio(self):
        foto = 'https://http2.mlstatic.com/D_NQ_NP_2X_1-MLB2_102025-F.webp'
        catalogo = 'https://http2.mlstatic.com/catalogo.webp'
        p = self.p|{'Produto':'X','Referência original':'https://example.com/','Item no catálogo':'Barone #1'}
        i = self.i|{'Anúncio':'X'}
        with patch.dict('os.environ',{'EVERYTHING_HELPER_MCP_TOKEN':'t'},clear=True), \
             patch.object(coleta,'publico',return_value=''), \
             patch.object(coleta,'foto_catalogo',return_value=[catalogo]), \
             patch.object(coleta.ofertas,'destaque_ml',return_value={'valor':1,'foto':foto}) as destaque:
            dados = coleta.detalhes(p,i)
            self.assertEqual((dados['Fotos para conferir'],dados['Fonte das imagens']),([foto],i['Página da loja']))
            for falha in [None,{'valor':1,'foto':''}]:
                destaque.return_value = falha
                dados = coleta.detalhes(p,i)
                self.assertEqual((dados['Fotos para conferir'],dados['Fonte das imagens']),([catalogo],'https://example.com/'))
            destaque.side_effect = RuntimeError
            self.assertEqual(coleta.detalhes(p,i)['Fotos para conferir'],[catalogo])

    def test_edicao_concorrente(self):
        with patch.object(coleta,'listar',return_value=[self.i]), patch.object(coleta,'detalhes',return_value={}), \
             patch.object(coleta,'redigir',return_value=dict(Resumo='Teste',Tag='')), \
             patch.object(coleta,'tabela',return_value=self.p|{'Descrição':'Editado'}) as table:
            self.assertEqual(coleta.enriquecer([self.p],{'9':'draft'}),0)
            table.assert_called_once_with(coleta.PRODUTOS,9)

    def test_anuncio_exato_so_leva_foto(self):
        i = self.i|{'Origem':coleta.ofertas.EXATO}
        with patch.object(coleta,'listar',return_value=[i]), patch.object(coleta,'tabela',return_value=self.p) as table, \
             patch.object(coleta,'detalhes',return_value={'Produto':'X','Fotos para conferir':['f']}), \
             patch.object(coleta,'redigir') as ia:
            self.assertEqual(coleta.enriquecer([self.p],{'9':'publish'}),0)
            self.assertEqual(coleta.enriquecer([self.p],{}),0)
            table.assert_not_called()
            self.assertEqual(coleta.enriquecer([self.p],{'9':'draft'}),1)
            ia.assert_not_called()
            self.assertIn('"Exato": true',table.call_args.args[2]['Evidências'])

    def test_situacao_do_site(self):
        def linha(i, status, resultado=''):
            return {'id':i,'Status':{'id':status},'Resultado':resultado}
        pub = coleta.ofertas.PUBLICADO
        rows = [linha(1,2689),linha(2,pub),linha(3,2691,coleta.REMOVIDO),linha(4,2691,'manual'),linha(5,2688),linha(6,pub),linha(7,2690)]
        site = {'1':'publish','2':'trash','3':'publish','4':'publish','5':'draft','6':'publish'}
        with patch.object(coleta,'api',return_value=site), patch.object(coleta,'tabela') as table:
            self.assertEqual(coleta.acompanhar_site(rows),(site,3))
            self.assertEqual([(m['id'],m['Status']) for m in table.call_args.args[2]['items']],[(1,pub),(2,2691),(3,pub)])
