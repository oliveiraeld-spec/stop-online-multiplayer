from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import json,time,secrets,threading,random,pathlib,os
rooms={}; lock=threading.Lock(); questions=['Nome de pessoa','Animal','Fruta','Cidade ou país','Profissão','Objeto','Cor','Comida','Filme ou série','Marca','Personagem','Esporte','Motivo para chegar atrasado','Coisa que dá medo','Presente ruim','Desculpa para não trabalhar','Algo que irrita','Coisa que tem no banheiro','Motivo para terminar um namoro','Coisa que tem numa festa','Algo que levaria para uma ilha','Coisa que dá vergonha','Algo que custa caro']
classic=['Nome de pessoa','Animal','Fruta','Cidade ou país','Profissão','Objeto','Cor','Comida','Filme ou série','Marca','Personagem','Esporte']
leve=['Minha sogra é','Meu chefe é','Meu vizinho é','Meu amigo é','Motivo para chegar atrasado','Coisa que dá medo','Presente ruim','Desculpa para não trabalhar','Algo que irrita','Coisa que tem no banheiro','Motivo para terminar um namoro','Coisa que tem numa festa','Algo que levaria para uma ilha','Coisa que dá vergonha','Algo que custa caro','Gíria','Nome de aplicativo','Personagem de desenho']
def state(r,p):
 if r['phase']=='play' and time.time()>=r['end']: r['phase']='review'
 return dict(phase=r['phase'],host=r['host']==p,players=[dict(id=k,name=v['name'],score=v['score']) for k,v in r['players'].items()],letter=r.get('letter',''),questions=r.get('questions',[]),remaining=max(0,int(r.get('end',0)-time.time()+.999)),answers=r['answers'].get(p,{}),review=r['answers'] if r['phase'] in ('review','done') else {},finished=list(r.get('finished',set())) if r['phase']=='play' else [],round=r['round'],pack=r.get('pack','classic'))
class Handler(BaseHTTPRequestHandler):
 def do_GET(self):
  if self.path not in ('/','/health'): self.send_error(404);return
  if self.path=='/health':
   self.send_response(200);self.end_headers();self.wfile.write(b'OK');return
  b=pathlib.Path(__file__).with_name('index.html').read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.end_headers();self.wfile.write(b)
 def do_POST(self):
  try:
   n=int(self.headers.get('Content-Length',0)); assert 0<n<20000
   d=json.loads(self.rfile.read(n)); a=d['action']; p=d.get('player'); c=d.get('room','').upper()
   with lock:
    if a=='create':
     c=secrets.token_hex(3).upper();p=secrets.token_urlsafe(18);pack=d.get('pack','classic');assert pack in ('classic','leve','custom'),'Pack inválido';custom=[x.strip()[:80] for x in str(d.get('custom','')).split('\n') if x.strip()][:40];assert pack!='custom' or len(custom)>=2,'Adicione pelo menos duas categorias';rooms[c]=dict(pack=pack,custom=custom,host=p,players={p:dict(name=str(d['name'])[:30],score=0)},phase='lobby',answers={},finished=set(),round=0)
    elif a=='join':
     r=rooms[c];assert r['phase']=='lobby','Sala já iniciada';assert len(r['players'])<20,'Sala cheia';p=secrets.token_urlsafe(18);r['players'][p]=dict(name=str(d['name'])[:30],score=0)
    r=rooms[c];assert p in r['players'],'Jogador inválido';state(r,p)
    if a=='start':
     assert p==r['host'] and r['phase'] in ('lobby','done');r.update(phase='play',end=time.time()+60,letter=random.choice('ABCDEFGHIJKLMNOPRSTUV'),questions=random.sample((classic if r['pack']=='classic' else leve if r['pack']=='leve' else r['custom']),min(8,len(classic if r['pack']=='classic' else leve if r['pack']=='leve' else r['custom']))),answers={},finished=set(),round=r['round']+1)
    elif a=='answer':
     assert r['phase']=='play','Tempo encerrado';q=int(d['q']);assert 0<=q<len(r['questions']);r['answers'].setdefault(p,{})[str(q)]=str(d['value'])[:120]
    elif a=='finish':
     assert r['phase']=='play','Tempo encerrado';r['finished'].add(p)
    elif a=='score':
     assert p==r['host'] and r['phase']=='review'; rejected=set(d.get('rejected',[]));
     for i in range(len(r['questions'])):
      vals={k:v.get(str(i),'').strip().casefold() for k,v in r['answers'].items()};valid={k:v for k,v in vals.items() if v.startswith(r['letter'].lower()) and k+':'+str(i) not in rejected}
      for k,v in valid.items():r['players'][k]['score']+=5 if list(valid.values()).count(v)>1 else 10
     r['phase']='done'
    out=dict(room=c,player=p,**state(r,p))
  except Exception as e:out={'error':str(e) or 'Operação indisponível'}
  b=json.dumps(out,ensure_ascii=False).encode();self.send_response(200);self.send_header('Content-Type','application/json');self.end_headers();self.wfile.write(b)
if __name__=='__main__':
 port=int(os.environ.get('PORT',8000));print(f'STOP ONLINE: http://localhost:{port}');ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
