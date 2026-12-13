"""Build the public, deterministic fixture in memory, without opening the local database."""
from datetime import date,timedelta
import json
from random import Random
from app import ROOT,connect,setup,add,change,snapshot

TODAY = date(2026,11,30)
NAMES = ['Oficina Horizonte','Estúdio Cedro','Clínica Amora','Móveis Girassol','Garagem Mirante','Casa Canela',
         'Ateliê Boreal','Clínica Aurora','Oficina Limoeiro','Marcenaria Cambuí','Espaço Anil','Studio Jasmim',
         'Oficina Pomar','Móveis Abacate','Estúdio Coral','Clínica Verbena','Garagem Ipê','Casa Junco']
CITIES = ['São Paulo','Jundiaí','Campinas','Sorocaba']
AREAS = [
    ('Automotivo','Orçamento por fotos','O formulário de orçamento pede o modelo do carro. Vale perguntar se as fotos chegam no primeiro contato.',
     'Oi! Quando alguém pede orçamento de pintura, quais fotos vocês precisam solicitar depois?'),
    ('Móveis sob medida','Triagem por ambiente','A galeria mostra ambientes residenciais. O pedido de orçamento pode começar com o cômodo e as medidas aproximadas.',
     'Olá! Quem pede um móvel sob medida já informa o ambiente e as medidas na primeira conversa?'),
    ('Serviços','Agendamento por unidade','Há duas unidades na mesma cidade. Confirmar se a equipe recebe pedidos para a unidade errada.',
     'Olá! Os clientes já indicam qual unidade preferem ao pedir um horário?')
]


def generate():
    rng = Random(219)
    db=connect(':memory:')
    setup(db)
    for i,name in enumerate(NAMES):
        sector,offer,obs,msg = AREAS[i%3]
        channel = ('E-mail','WhatsApp','Telefone')[i%3]
        start = TODAY-timedelta(days=50+rng.randint(0,20))
        oid = add(db,dict(empresa=name,cidade=CITIES[i%4],origem=['Pesquisa web','Indicação'][i%2],
                          classe='A' if i<10 else 'B',segmento=sector,oferta=offer,observacao=obs,
                          mensagem=msg,ordem=i,canal_comercial='Canal fictício · '+channel))
        def event(action,offset=0,**kwargs):
            version=db.execute('SELECT version FROM opportunities WHERE id=?',(oid,)).fetchone()[0]
            change(db,dict(id=oid,version=version,action=action,channel=channel,
                           day=(start+timedelta(days=offset)).isoformat(),**kwargs))
        event('Tempo',-1,minutes=rng.randrange(10,55,5),kind='Prospecção')
        if i!=2:
            event('Pronto')
        if i not in [0,2,5]:
            event('Contato')
            if i not in [3,8,10,11,16]:
                event('Resposta',1)
                if i not in [1,7]:
                    event('Proposta',2,amount=60000)
                    if i in [4,6,9,13,14]:
                        value = rng.choice([75000,90000,120000])
                        event('Proposta',3,amount=value)
                        event('Aceite',5)
                        event('Tempo',6,minutes=rng.randrange(240,660,30),kind='Entrega')
                        event('Pagamento',rng.randint(6,10),amount=value//2)
                        if i!=4:
                            event('Pagamento',18,amount=value//2)
                    elif i in [12,17]:
                        event('Perdido',7)
        stage=db.execute('SELECT stage FROM opportunities WHERE id=?',(oid,)).fetchone()[0]
        task={'Pronto':'Revisar abordagem','Contatado':'Conferir retorno','Respondeu':'Combinar escopo',
              'Proposta':'Revisar proposta','Em revisão':'Confirmar canal','Ganho':'Conferir saldo','Perdido':'Encerrada'}[stage]
        due=(TODAY+timedelta(days=i//2)).isoformat() if stage!='Perdido' else ''
        db.execute('UPDATE opportunities SET task=?,due=? WHERE id=?',(task,due,oid))
    out=snapshot(db,TODAY.isoformat())
    db.close()
    return out


if __name__=='__main__':
    result=generate()
    (ROOT/'docs/example.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(result['channels'])
