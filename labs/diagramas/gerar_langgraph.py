# Gera os SVGs em passos do post LangGraph (pt).
from html import escape
OUT='_includes/diagramas/'
def attrs(on=None,frm=None):
    return (f' data-on="{on}"' if on else '')+(f' data-from="{frm}"' if frm else '')
def box(x,y,w,h,title,sub=(),on=None,frm=None,cls=''):
    lines=[title]+list(sub); top=y+h/2-(len(lines)-1)*9+5
    s=f'<g class="cx {cls}"{attrs(on,frm)}><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9"/>'
    for i,l in enumerate(lines):
        s+=f'<text x="{x+w/2}" y="{top+i*18}" text-anchor="middle" class="{"t" if i==0 else "s"}">{escape(l)}</text>'
    return s+'</g>'
def arrow(pid,d,on=None,frm=None):
    return f'<path class="seta" d="{d}" marker-end="url(#{pid})"{attrs(on,frm)}/>'
def zone(x,y,w,h,label):
    return f'<rect class="zona" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/><text class="t" x="{x+16}" y="{y+26}">{escape(label)}</text>'
def text(x,y,t,frm=None,a='middle'):
    return f'<text class="s" x="{x}" y="{y}" text-anchor="{a}"{attrs(frm=frm)}>{escape(t)}</text>'
def save(name,pid,h,label,body):
    head=(f'<svg viewBox="0 0 900 {h}" role="img" aria-label="{escape(label)}" xmlns="http://www.w3.org/2000/svg">'
          f'<defs><marker id="{pid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" fill="#8C8C8C"/></marker></defs>')
    open(OUT+name,'w').write(head+''.join(body)+'</svg>\n')

# 1. antes e depois
a='ad'
save('antes-depois-pt.svg',a,450,'Antes: um agent com os passos no prompt. Depois: um grafo com nós, ferramentas chamadas pelo código e estado no Postgres.',[
 zone(10,10,280,430,'Antes: estado no prompt'),
 box(60,55,180,46,'agendamento',on='1'),
 box(40,135,220,108,'Agent LLM',['6 passos escritos no prompt','o modelo decide a ordem','e as ferramentas'],on='1 2',cls='alerta'),
 box(40,285,100,54,'MCPs',['ferramentas'],on='1'),
 box(160,285,100,54,'Plane',['único estado'],on='2',cls='alerta'),
 arrow(a,'M150 101V133',on='1'),arrow(a,'M100 243V283',on='1'),arrow(a,'M200 243V283',on='1 2'),
 text(150,385,'sem retomada · ordem não garantida',frm=2),
 zone(310,10,580,430,'Depois: estado no código'),
 box(330,135,96,50,'gatilho',on='3',frm=3),
 box(458,135,96,50,'coletar',on='3',frm=3),
 box(586,135,110,50,'especificar',on='4',frm=3),
 box(728,135,110,50,'criticar',on='4',frm=3),
 box(728,250,110,50,'interrupt',['pergunta'],on='5',frm=5,cls='alerta'),
 box(586,250,110,50,'publicar',on='6',frm=3),
 arrow(a,'M426 160H456',on='3',frm=3),arrow(a,'M554 160H584',on='3 4',frm=3),arrow(a,'M696 160H726',on='4',frm=3),
 arrow(a,'M783 135C783 90 641 90 641 133',on='4',frm=4),text(712,88,'refazer (no máximo 2x)',frm=4),
 arrow(a,'M783 185V248',on='5',frm=5),arrow(a,'M740 185L670 248',on='6',frm=3),
 box(428,250,128,54,'MCPs',['chamados pelo código'],on='3',frm=3),
 arrow(a,'M506 185V248',on='3',frm=3),
 box(586,355,110,54,'Plane',['interface'],on='6',frm=6),
 arrow(a,'M641 300V353',on='6',frm=6),
 box(712,355,166,54,'Postgres',['checkpointer durável'],on='5',frm=5),
 arrow(a,'M783 300V353',on='5',frm=5),
])

# 2. triagem
t='tr'
save('triagem-pt.svg',t,290,'Fluxo de triagem: pegar, contexto, especificar, criticar; depois publicar, refazer ou perguntar.',[
 box(20,100,120,58,'pegar',['pedido'],on='1'),
 box(180,100,140,58,'contexto',['em paralelo'],on='1'),
 box(360,100,150,58,'especificar',['LLM redige'],on='2 4'),
 box(550,100,140,58,'criticar',['2ª chamada'],on='3 4 5 6',cls='alerta'),
 box(750,30,130,58,'publicar',['ok'],on='5',frm=3),
 box(750,180,130,58,'perguntar',['falta_info'],on='6',frm=3,cls='alerta'),
 arrow(t,'M140 129H178',on='1'),arrow(t,'M320 129H358',on='2'),arrow(t,'M510 129H548',on='3'),
 arrow(t,'M690 115L748 68',on='5',frm=3),arrow(t,'M690 143L748 200',on='6',frm=3),
 arrow(t,'M620 158C620 240 435 240 435 160',on='4',frm=4),text(527,246,'refazer: contador no estado, máximo 2',frm=4),
])

# 3. arquitetura
q='aq'
save('arquitetura-pt.svg',q,440,'Arquitetura: gatilhos, serviço langgraph-flows, componentes reaproveitados e plataforma nova.',[
 zone(10,10,200,250,'Gatilhos'),
 box(30,50,160,48,'CronJob',['saúde 07:30'],on='1'),
 box(30,112,160,48,'CronJob',['triagem de hora em hora'],on='1'),
 box(30,194,160,48,'webhook',['próximo passo']),
 zone(260,10,360,250,'langgraph-flows'),
 box(290,55,300,48,'API + /ui',on='1 4'),
 box(290,120,300,48,'4 grafos',['um Deployment, imagem única'],on='2 3 5',frm=2),
 box(290,185,300,48,'MCP dos fluxos',on='4',frm=4),
 zone(670,10,220,250,'Já existia'),
 box(690,50,180,54,'MCPs',['tarefas, Grafana, RAG'],on='2'),
 box(690,118,180,48,'LLM local',['GPU doméstica'],on='3'),
 box(690,190,180,54,'kagent',['agora cliente MCP'],on='4',frm=4),
 arrow(q,'M190 74H240Q260 74 288 79',on='1'),arrow(q,'M190 136C235 136 240 85 288 84',on='1'),
 arrow(q,'M590 135L688 82',on='2',frm=2),arrow(q,'M590 144H688',on='3',frm=3),arrow(q,'M690 217L592 209',on='4',frm=4),
 '<rect class="zona" x="10" y="290" width="880" height="140" rx="12"/><text class="t" x="874" y="417" text-anchor="end">Plataforma nova: self-hosted, via GitOps</text>',
 box(30,320,210,68,'CloudNativePG',['checkpoints + PITR'],on='5',frm=5),
 box(250,320,200,68,'Object store S3',['dados em NFS no NAS'],on='6',frm=6),
 box(460,320,200,68,'registry OCI Zot',['build dentro do cluster'],on='7',frm=7),
 box(670,320,200,68,'OpenTelemetry',['span por nó do grafo'],on='7',frm=7),
 arrow(q,'M290 144C225 160 225 260 135 318',on='5',frm=5),arrow(q,'M240 354H248',on='6',frm=6),
])
