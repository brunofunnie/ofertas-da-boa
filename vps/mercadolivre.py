"""Retornos da aplicação do Mercado Livre: autorização OAuth e notificações.

Fica desligado até ML_ATIVO=sim, com ML_APP_ID e ML_SECRET preenchidos.
Uso no container: python mercadolivre.py conectar | testar MLB123 [MLB456…]
"""
import base64
import fcntl
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

BASE = '/webhook/mercadolivre/'
RETORNO = 'https://ofertasdaboa.com.br' + BASE + 'callback'
AUTORIZAR = 'https://auth.mercadolivre.com.br/authorization'
API = 'https://api.mercadolibre.com'
CREDENCIAIS = Path('/run/secrets/mercadolivre')
DADOS = Path('/dados')
VALIDADE = 600
TOPICOS = {'items': r'/items/MLB\d+', 'items_prices': r'/items/MLB\d+/[\w/?=&.-]+',
           'public_offers': r'/seller-promotions/offers/[\w-]+'}


class SemRedirecionamento(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def config():
    """Lê a cada uso, para ativar sem recriar o serviço. Vazio enquanto a aplicação estiver desligada."""
    try:
        c = dict(l.strip().split('=', 1) for l in CREDENCIAIS.read_text().splitlines() if '=' in l)
    except OSError:
        return {}
    return c if c.get('ML_ATIVO') == 'sim' and c.get('ML_APP_ID') and c.get('ML_SECRET') else {}


def ler(nome):
    try:
        return json.loads((DADOS / nome).read_text())
    except (OSError, ValueError):
        return {}


def gravar(nome, dados):
    novo = DADOS / (nome + '.novo')
    with os.fdopen(os.open(novo, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:
        json.dump(dados, f)
        f.flush()
        os.fsync(f.fileno())
    novo.replace(DADOS / nome)


@contextmanager
def trava():
    with (DADOS / 'trava').open('w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def chamar(caminho, dados=None, token=''):
    headers = {'Accept':'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = Request(API + caminho, data=urlencode(dados).encode() if dados else None, headers=headers)
    with build_opener(SemRedirecionamento).open(req, timeout=20) as r:
        return json.load(r)


def guardar_token(resposta):
    gravar('token.json', {'access_token':resposta['access_token'], 'refresh_token':resposta['refresh_token'],
                          'user_id':resposta['user_id'], 'expira':time.time() + resposta['expires_in']})


def conectar():
    c = config()
    if not c:
        raise SystemExit('Aplicação desligada. Preencha as credenciais e ML_ATIVO=sim depois da aprovação.')
    estado, verificador = secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    with trava():
        gravar('pendente.json', {'estado':estado, 'verificador':verificador, 'expira':time.time() + VALIDADE})
    desafio = base64.urlsafe_b64encode(hashlib.sha256(verificador.encode()).digest()).rstrip(b'=').decode()
    return AUTORIZAR + '?' + urlencode({'response_type':'code', 'client_id':c['ML_APP_ID'], 'redirect_uri':RETORNO,
                                        'state':estado, 'code_challenge':desafio, 'code_challenge_method':'S256'})


def concluir(query):
    """Troca o código pelo token. O pedido precisa ter saído de conectar() e só vale uma vez."""
    q = {k:v[0] for k, v in parse_qs(query).items()}
    if not q.keys() & {'code', 'error'}:
        return 200, 'Este endereço recebe o retorno de autorização do Mercado Livre.'
    c = config()
    if not c:
        return 503, 'A integração com o Mercado Livre ainda não está ativa.'
    with trava():
        pendente = ler('pendente.json')
        if (not pendente or pendente['expira'] < time.time()
                or not hmac.compare_digest(pendente['estado'].encode(), q.get('state', '').encode())):
            return 400, 'Pedido de autorização inválido ou vencido. Comece de novo.'
        (DADOS / 'pendente.json').unlink()
        if 'code' not in q:
            return 400, 'A autorização foi recusada no Mercado Livre.'
        try:
            guardar_token(chamar('/oauth/token', {
                'grant_type':'authorization_code', 'client_id':c['ML_APP_ID'], 'client_secret':c['ML_SECRET'],
                'code':q['code'], 'redirect_uri':RETORNO, 'code_verifier':pendente['verificador']}))
        except Exception as exc:
            print('Autorização não concluída:', type(exc).__name__, getattr(exc, 'code', ''), flush=True)
            return 502, 'O Mercado Livre não concluiu a autorização. Comece de novo.'
    print('Conta conectada.', flush=True)
    return 200, 'Conta conectada. Você já pode fechar esta página.'


def token():
    c = config()
    if not c:
        raise RuntimeError('aplicação desligada')
    # O refresh_token só vale uma vez. A trava impede duas renovações ao mesmo tempo.
    with trava():
        t = ler('token.json')
        if not t:
            raise RuntimeError('conta não conectada')
        if t['expira'] < time.time() + 300:
            guardar_token(chamar('/oauth/token', {'grant_type':'refresh_token', 'client_id':c['ML_APP_ID'],
                                                  'client_secret':c['ML_SECRET'], 'refresh_token':t['refresh_token']}))
            t = ler('token.json')
        return t['access_token']


def notificar(corpo):
    """A notificação não é assinada. Ela serve só de aviso, e nada muda no site por causa dela."""
    try:
        n = json.loads(corpo)
        topico, recurso, app = str(n['topic']), str(n['resource']), str(n['application_id'])
    except (ValueError, KeyError, TypeError):
        return 400
    c = config()
    if c and app != c['ML_APP_ID']:
        return 403
    if re.fullmatch(TOPICOS.get(topico, r'(?!)'), recurso):
        print('Notificação' if c else 'Notificação descartada (desligado):', topico, recurso, flush=True)
    return 200


def testar(ids):
    """Mostra o que a API libera em anúncios de terceiros. Não grava nem publica."""
    t = token()
    for i in ids:
        for tipo in ('products', 'items'):
            try:
                print(i, tipo, 200, 'fotos:', len(chamar(f'/{tipo}/{i}', token=t).get('pictures') or []))
            except HTTPError as e:
                print(i, tipo, e.code)


class Handler(BaseHTTPRequestHandler):
    timeout = 10
    server_version = sys_version = ''

    def log_message(self, *args):
        """O endereço de retorno traz o código de autorização e não pode ir para o log."""

    def responder(self, status, texto, tipo='text/plain'):
        corpo = texto.encode()
        self.send_response(status)
        for k, v in {'Content-Type':tipo + '; charset=utf-8', 'Content-Length':len(corpo), 'Cache-Control':'no-store',
                     'Referrer-Policy':'no-referrer', 'X-Content-Type-Options':'nosniff', 'X-Robots-Tag':'noindex'}.items():
            self.send_header(k, str(v))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != BASE + 'callback':
            return self.responder(405 if url.path == BASE + 'notificacoes' else 404, 'Não disponível.')
        self.responder(*concluir(url.query))

    def do_POST(self):
        if self.path != BASE + 'notificacoes':
            return self.responder(404, 'Não disponível.')
        tamanho = self.headers.get('Content-Length', '')
        if not tamanho.isdigit() or int(tamanho) > 16384:
            return self.responder(413, 'Tamanho inválido.')
        status = notificar(self.rfile.read(int(tamanho)))
        self.responder(status, json.dumps({'ok':status == 200}), 'application/json')


if __name__ == '__main__':
    acao = sys.argv[1] if len(sys.argv) > 1 else ''
    if acao == 'conectar':
        print(conectar())
    elif acao == 'testar':
        testar(sys.argv[2:])
    else:
        ThreadingHTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
