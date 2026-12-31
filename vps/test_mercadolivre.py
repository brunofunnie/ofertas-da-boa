import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
import mercadolivre as ml

LIGADO = 'ML_ATIVO=sim\nML_APP_ID=123\nML_SECRET=segredo\n'
RESPOSTA = {'access_token':'a1','refresh_token':'r1','user_id':7,'expires_in':21600}


@patch('builtins.print')
class MercadoLivre(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        ml.DADOS, ml.CREDENCIAIS = Path(pasta.name), Path(pasta.name)/'cred'
        ml.CREDENCIAIS.write_text(LIGADO)

    def pedir(self):
        return {k:v[0] for k, v in parse_qs(urlsplit(ml.conectar()).query).items()}

    def test_desligado(self, _):
        for texto in ['', LIGADO.replace('sim','nao'), LIGADO.replace('segredo','')]:
            ml.CREDENCIAIS.write_text(texto)
            self.assertEqual(ml.concluir('')[0],200)
            self.assertEqual(ml.concluir('code=x&state=y')[0],503)
            with self.assertRaises(SystemExit):
                ml.conectar()
            with self.assertRaises(RuntimeError):
                ml.token()

    def test_autorizacao(self, _):
        q = self.pedir()
        self.assertEqual((q['redirect_uri'],q['code_challenge_method']),(ml.RETORNO,'S256'))
        with patch.object(ml,'chamar',return_value=RESPOSTA) as api:
            for ruim in ['code=c','code=c&state=errado','code=c&state=%C3%A9']:
                self.assertEqual(ml.concluir(ruim)[0],400)
            api.assert_not_called()
            self.assertEqual(ml.concluir('code=c&state='+q['state'])[0],200)
            self.assertEqual(api.call_args.args[1]['code'],'c')
            self.assertEqual(ml.concluir('code=c&state='+q['state'])[0],400)
            self.assertEqual(api.call_count,1)
        self.assertEqual((ml.DADOS/'token.json').stat().st_mode & 0o777,0o600)

    def test_autorizacao_recusada_ou_vencida(self, _):
        q = self.pedir()
        self.assertEqual(ml.concluir('error=access_denied&state='+q['state'])[0],400)
        q = self.pedir()
        with patch.object(ml.time,'time',return_value=time.time()+ml.VALIDADE+1):
            self.assertEqual(ml.concluir('code=c&state='+q['state'])[0],400)

    def test_renovacao(self, _):
        ml.guardar_token(RESPOSTA)
        with patch.object(ml,'chamar') as api:
            self.assertEqual(ml.token(),'a1')
            api.assert_not_called()
            ml.guardar_token(RESPOSTA|{'expires_in':10})
            api.return_value = RESPOSTA|{'access_token':'a2','refresh_token':'r2'}
            self.assertEqual((ml.token(),ml.token()),('a2','a2'))
            self.assertEqual(api.call_count,1)
            self.assertEqual(api.call_args.args[1]['refresh_token'],'r1')
        self.assertEqual(ml.ler('token.json')['refresh_token'],'r2')

    def test_notificacao(self, log):
        def enviar(**extra):
            return ml.notificar(json.dumps({'topic':'items','resource':'/items/MLB1','application_id':123}|extra))
        self.assertEqual((enviar(),log.call_count),(200,1))
        self.assertEqual(enviar(topic='public_offers',resource='/seller-promotions/offers/1'),200)
        self.assertEqual(log.call_count,2)
        self.assertEqual((enviar(topic='outro'),enviar(resource='/items/MLB1\nfalso'),log.call_count),(200,200,2))
        self.assertEqual(enviar(application_id=9),403)
        self.assertEqual([ml.notificar(x) for x in (b'x',b'[]',b'{}',b'\xff')],[400]*4)
