"""Offline, single-user sales desk. No outbound integrations."""
import argparse
import csv
import json
import os
import sqlite3
import unicodedata
import urllib.request
import webbrowser
from contextlib import closing
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOME = Path(os.getenv('LOCALAPPDATA', Path.home())) / 'BalchunaSales'
DB = HOME / 'sales.sqlite3'
HOST = '127.0.0.1:8765'
URL = 'http://' + HOST
CHANNELS = ('E-mail', 'WhatsApp', 'Telefone', 'Instagram', 'LinkedIn', 'Outro')
STAGES = ('Em revisão','Pronto','Contatado','Respondeu','Proposta','Ganho','Perdido','Não contatar')


def connect(path=DB):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db


def setup(db):
    db.executescript((ROOT/'sql/schema.sql').read_text(encoding='utf-8'))


def key(text):
    return ''.join(ch for ch in unicodedata.normalize('NFKD', text.casefold()) if ch.isalnum())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def add(db, row):
    name, city = row['empresa'].strip(), row['cidade'].strip()
    require(key(name) and key(city), 'Informe empresa e cidade.')
    identity = key(name)+'|'+key(city.removesuffix('-SP'))
    if db.execute('SELECT 1 FROM companies WHERE identity=?',(identity,)).fetchone():
        raise ValueError('Empresa e cidade já cadastradas. Revise a ficha existente.')
    vals = [row.get(x,'') for x in ('segmento','origem','site','canal_comercial','fonte_1','fonte_2','observacao','classe')]
    cid = db.execute('INSERT INTO companies VALUES(NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                     (name,city,identity,*vals,row.get('nota') or None,row.get('data_consulta',''),
                      json.dumps(row,ensure_ascii=False))).lastrowid
    return db.execute('''INSERT INTO opportunities(company,offer,task,due,draft,priority)
                         VALUES(?,?,?,?,?,?)''',
                      (cid,row.get('oferta',''),row.get('tarefa','Validar canal e histórico'),
                       row.get('data',''),row.get('mensagem',''),int(row.get('ordem') or 100))).lastrowid


def import_csv(db, path):
    added = skipped = 0
    with open(path,encoding='utf-8-sig',newline='') as stream:
        for row in csv.DictReader(stream,delimiter=';'):
            require('empresa' in row and 'cidade' in row,'O CSV precisa das colunas empresa e cidade.')
            try:
                add(db,row)
                added += 1
            except ValueError as err:
                if 'já cadastradas' not in str(err):
                    raise
                skipped += 1
    return added, skipped


def change(db, data):
    action = data['action']
    if action=='new':
        return add(db, {k:data.get(k,'') for k in ('empresa','cidade','segmento','site','canal_comercial','oferta','origem','observacao')})
    oid = int(data['id'])
    row = db.execute('''SELECT * FROM opportunities JOIN ledger USING(id) WHERE id=?''',(oid,)).fetchone()
    require(row and db.execute('UPDATE opportunities SET version=version+1 WHERE id=? AND version=?',
                               (oid,data['version'])).rowcount, 'Ficha alterada. Recarregue a página.')
    stage = row['stage']
    closed = stage in ('Perdido','Não contatar')
    day = data.get('day') or date.today().isoformat()
    require(date.fromisoformat(day)<=date.today(),'Registre apenas fatos ocorridos.')
    note = data.get('note','').strip()
    if action=='save':
        due = data.get('due','')
        if due:
            date.fromisoformat(due)
        db.execute('UPDATE opportunities SET task=?,due=?,draft=?,offer=? WHERE id=?',
                   (data['task'],due,data['draft'],data['offer'],oid))
        db.execute('UPDATE companies SET contact=? WHERE id=?',(data['contact'],row['company']))
        return oid
    if action in ('Contato','Resposta'):
        require(not closed, 'Ficha encerrada.')
        require(data['channel'] in CHANNELS,'Escolha o canal.')
        if action=='Resposta':
            require(row['first_touch'] and day>=row['first_touch'],'Registre o contato inicial primeiro.')
            if stage=='Contatado':
                stage = 'Respondeu'
        elif stage in ('Pronto','Em revisão'):
            require(stage=='Pronto','Confira o canal e marque a ficha como pronta.')
            stage = 'Contatado'
        db.execute('INSERT INTO contacts VALUES(NULL,?,?,?,?,?)',(oid,day,action,data['channel'],note))
        note = ''
    elif action=='Proposta':
        require(not closed and not row['booked'] and row['first_touch'] and day>=row['first_touch'],
                'Registre o contato e confira a data antes da proposta.')
        require(not db.execute('SELECT 1 FROM proposals WHERE opp=? AND day>?',(oid,day)).fetchone(),
                'Uma revisão precisa ter data igual ou posterior à proposta anterior.')
        db.execute('INSERT INTO proposals VALUES(NULL,?,?,?,NULL)',(oid,day,int(data['amount'])))
        stage = 'Proposta'
    elif action=='Aceite':
        require(stage=='Proposta','Registre a proposta primeiro.')
        require(db.execute('''UPDATE proposals SET accepted=? WHERE id=(SELECT max(id) FROM proposals WHERE opp=?)
                              AND day<=?''',(day,oid,day)).rowcount,'Confira a data de aceite.')
        stage = 'Ganho'
    elif action=='Pagamento':
        amount = int(data['amount'])
        require(0<amount<=row['booked']-row['paid'],'O pagamento precisa caber no saldo contratado.')
        require(db.execute('SELECT 1 FROM proposals WHERE opp=? AND accepted<=?',(oid,day)).fetchone(),
                'A data é anterior ao aceite.')
        db.execute('INSERT INTO payments VALUES(NULL,?,?,?)',(oid,day,amount))
    elif action=='Tempo':
        require(data['kind'] in ('Prospecção','Entrega','Retrabalho'),'Escolha o tipo de trabalho.')
        db.execute('INSERT INTO hours VALUES(NULL,?,?,?,?)',(oid,day,int(data['minutes']),data['kind']))
    elif action=='Nota':
        require(note,'Escreva a nota.')
    elif action in ('Pronto','Perdido','Não contatar'):
        require(not closed and (action=='Não contatar' or not row['booked']),'Ficha já encerrada ou ganha.')
        require(action!='Pronto' or stage=='Em revisão','Ficha já conferida.')
        stage = action
        note = action + (' · '+note if note else '')
    else:
        raise ValueError('Ação desconhecida.')
    if note:
        db.execute('INSERT INTO notes VALUES(NULL,?,?,?)',(oid,day,note))
    if stage!=row['stage']:
        db.execute("UPDATE opportunities SET stage=?,task='',due='' WHERE id=?",(stage,oid))
    return oid


def snapshot(db,today=None):
    today = today or date.today().isoformat()
    result = []
    for r in db.execute('''SELECT o.*,c.name,c.city,c.segment,c.source,c.grade,c.score,c.site,c.contact,
                           c.link1,c.link2,c.evidence,c.checked,l.* FROM opportunities o JOIN companies c
                           ON c.id=o.company JOIN ledger l ON l.id=o.id ORDER BY o.priority,c.name'''):
        item = dict(r)
        item['latest_quote'] = db.execute('SELECT (SELECT cents FROM proposals WHERE opp=? ORDER BY id DESC LIMIT 1)',(r['id'],)).fetchone()[0]
        item['history'] = [dict(v) for v in db.execute("""
        SELECT day, kind||' · '||channel AS event,note,0 cents FROM contacts WHERE opp=:id
        UNION ALL SELECT day,'Proposta','',cents FROM proposals WHERE opp=:id
        UNION ALL SELECT accepted,'Aceite','',cents FROM proposals WHERE opp=:id AND accepted IS NOT NULL
        UNION ALL SELECT day,'Pagamento','',cents FROM payments WHERE opp=:id
        UNION ALL SELECT day,kind,minutes||' min',0 FROM hours WHERE opp=:id
        UNION ALL SELECT day,'Nota',note,0 FROM notes WHERE opp=:id ORDER BY day DESC""",{'id':r['id']})]
        result.append(item)
    sql = (ROOT/'sql/channels.sql').read_text(encoding='utf-8')
    return dict(rows=result,channels=[dict(r) for r in db.execute(sql,{'today':today})],today=today)


def backup(db):
    folder = HOME/'backups'
    folder.mkdir(parents=True,exist_ok=True)
    path = folder/(datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.sqlite3')
    with closing(sqlite3.connect(path)) as target:
        db.backup(target)
    return path


class Handler(BaseHTTPRequestHandler):
    def send(self, body, mime='application/json', status=200):
        if not isinstance(body,bytes):
            body = json.dumps(body,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host')!=HOST:
            return self.send({},status=403)
        if self.path=='/api':
            with closing(connect()) as db:
                db.execute('BEGIN')
                return self.send(snapshot(db))
        if self.path=='/health':
            return self.send('BalchunaSales')
        files = {'/':('index.html','text/html; charset=utf-8'),'/app.css':('app.css','text/css'),
                 '/app.js':('app.js','text/javascript')}
        for font in ('bricolage-grotesque','dm-sans'):
            path = 'fonts/'+font+'.woff2'
            files['/'+path] = (path,'font/woff2')
        if self.path not in files:
            return self.send({},status=404)
        name,mime = files[self.path]
        self.send((ROOT/'docs'/name).read_bytes(),mime)

    def do_POST(self):
        if (self.headers.get('Host')!=HOST or self.headers.get('Origin')!=URL or self.path!='/api'
                or self.headers.get('Content-Type')!='application/json'):
            return self.send({},status=403)
        try:
            size = int(self.headers['Content-Length'])
            require(0<size<100000,'Pedido muito grande.')
            data = json.loads(self.rfile.read(size))
            with closing(connect()) as db:
                if data['action']=='backup':
                    return self.send({'path':str(backup(db))})
                with db:
                    db.execute('BEGIN IMMEDIATE')
                    oid = change(db,data)
                    out = snapshot(db)
                    out['selected'] = oid
                self.send(out)
        except (KeyError,ValueError,TypeError,sqlite3.IntegrityError,OverflowError) as err:
            self.send({'error':str(err) if isinstance(err,ValueError) else 'Revise os campos e valores.'},status=400)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--open',action='store_true')
    parser.add_argument('--csv')
    args = parser.parse_args()
    HOME.mkdir(parents=True,exist_ok=True)
    with closing(connect()) as conn:
        setup(conn)
        if args.csv:
            backup(conn)
            with conn:
                print('Novos / duplicados:',import_csv(conn,args.csv))
            raise SystemExit
    try:
        server = ThreadingHTTPServer(('127.0.0.1',8765), Handler)
    except OSError:
        with urllib.request.urlopen(URL+'/health',timeout=3) as resp:
            if json.load(resp)!='BalchunaSales':
                raise RuntimeError('Porta ocupada.')
        if args.open:
            webbrowser.open(URL)
        raise SystemExit
    print(URL, '· Ctrl+C para encerrar.')
    if args.open:
        webbrowser.open(URL)
    server.serve_forever()
