"""Gera os diagramas em passos (pt e en) e liga cada um ao post.

Uso, na raiz do repositório:  python3 labs/diagramas/gerar.py
Textos no formato "português|english" (sem "|", vale para os dois).
Cada passo lista os nós em destaque; um nó aparece no primeiro passo em que é citado
(ou desde o início, se nunca for citado) e as setas acompanham o nó de destino.
"""
from html import escape

OUT = '_includes/diagramas/'


def box(i, x, y, w, h, text, cls=''):
    return dict(i=i, x=x, y=y, w=w, h=h, text=text, cls=cls)


def clip(a, b):
    """Ponto na borda da caixa a, na direção do centro de b."""
    ax, ay = a['x'] + a['w'] / 2, a['y'] + a['h'] / 2
    bx, by = b['x'] + b['w'] / 2, b['y'] + b['h'] / 2
    dx, dy = bx - ax, by - ay
    k = min(a['w'] / 2 / abs(dx) if dx else 9e9, a['h'] / 2 / abs(dy) if dy else 9e9)
    return ax + dx * k, ay + dy * k


D = {
 'calibrar-ambiente': dict(h=300, label='Onde cada peça roda|Where each piece runs',
  zones=[(210, 20, 280, 260, 'Roteador semântico|Semantic router', '4 vCPU · 6 GB · sem GPU|4 vCPU · 6 GB · no GPU')],
  boxes=[box('cli', 20, 100, 140, 70, 'Cliente|Client;OpenCode'),
         box('vela', 240, 130, 220, 100, 'Vela-2.0-0.3B;responde as|answers the;perguntas de decisão|decision questions', 'alerta'),
         box('main', 590, 45, 290, 80, 'Modelo principal|Main model;Qwen3.6-35B-A3B · RX 7900 XTX'),
         box('fb', 590, 195, 290, 80, 'Fallback;Qwen3-14B · RX 9060 XT')],
  arrows=[('cli', 'vela'), ('vela', 'main'), ('main', 'fb', 'se o principal falhar|if the main one fails')],
  steps=[('cli vela', 'O pedido do cliente chega ao roteador antes de qualquer GPU.|The client request reaches the router before any GPU.'),
         ('vela', 'O classificador roda em CPU e responde as perguntas de decisão.|The classifier runs on CPU and answers the decision questions.'),
         ('main', 'O pedido segue para o modelo principal.|The request goes to the main model.'),
         ('fb', 'Se o principal falhar, o fallback atende.|If the main model fails, the fallback takes over.')]),
 'flagger-ambiente': dict(h=440, label='Um host, dois clusters, o mesmo laboratório duas vezes|One host, two clusters, the same lab twice',
  zones=[(10, 10, 430, 390, 'Cluster a', 'Kubernetes 1.36 (k0s) · Istio 1.31.1'), (460, 10, 430, 390, 'Cluster b', 'Kubernetes 1.36 (k0s) · Istio 1.31.1')],
  boxes=[b for s, x in (('a', 30), ('b', 480)) for b in (
         box('fl' + s, x, 75, 390, 70, 'Flagger 1.45.0;decide promover ou reverter|decides to promote or roll back', 'verm'),
         box('app' + s, x, 165, 390, 70, 'app-fl-primary ∣ app-fl (canary);mesmo app, σ=0,1, 1 pod cada|same app, σ=0.1, 1 pod each', 'alerta'),
         box('lg' + s, x, 290, 185, 70, 'gerador de carga|load generator;2 pods × 8 workers'),
         box('pr' + s, x + 205, 290, 185, 70, 'Prometheus;retenção 72 h|72 h retention'))],
  arrows=[(a + s, b + s) for s in 'ab' for a, b in (('lg', 'app'), ('app', 'pr'), ('fl', 'app'))],
  notes=[(450, 425, 'Host Proxmox: 2 VMs, um nó k0s em cada · runner + coletor fora do cluster, via port-forward|Proxmox host: 2 VMs, one k0s node each · runner + collector outside the cluster, port-forward')],
  steps=[('lga lgb appa appb', 'O gerador de carga chama o mesmo app, com metade das requisições em x-canary.|The load generator calls the same app, half the requests with x-canary.'),
         ('pra prb', 'O Prometheus de cada cluster guarda 72 horas de métricas.|Each cluster’s Prometheus keeps 72 hours of metrics.'),
         ('fla flb', 'Em cada cluster, o Flagger decide promover ou reverter.|In each cluster, Flagger decides to promote or roll back.')]),
 'flagger-arquitetura': dict(h=440, label='O mesmo tráfego, duas formas de decidir|The same traffic, two ways to decide',
  zones=[(10, 10, 690, 420, 'Cluster a (o cluster b é idêntico)|Cluster a (cluster b is identical)', '')],
  boxes=[box('lg', 25, 90, 170, 90, 'Gerador de carga|Load generator;2 pods;30% relatório lento|30% slow report'),
         box('env', 245, 90, 180, 90, 'Sidecar Envoy;metade das requisições|half of the requests;com x-canary|with x-canary'),
         box('v1', 520, 45, 165, 70, 'app-fl-primary;versão atual|current version'),
         box('v2', 520, 160, 165, 80, 'app-fl (canary);versão nova,|new version,;com a falha|with the fault', 'alerta'),
         box('run', 725, 135, 165, 130, 'Runner;liga a falha pelo|turns the fault on;admin do app:|via app admin:;10% do dashboard,|10% of dashboard,;+0,5 s por 8 min|+0.5 s for 8 min', 'verm'),
         box('prom', 300, 315, 210, 80, 'Prometheus;as mesmas requisições,|the same requests,;lidas de dois lados|read from two sides'),
         box('flg', 30, 305, 200, 100, 'Flagger 1.45;p99 canary ÷ primary;e taxa de sucesso|and success rate;→ promove ou reverte|→ promote or roll back', 'verm'),
         box('det', 725, 310, 165, 90, 'Detector;métricas por função|per-function metrics;→ alarme por função|→ alarm per function', 'alerta')],
  arrows=[('lg', 'env'), ('env', 'v1', 'sem header|no header'), ('env', 'v2', 'x-canary'), ('run', 'v2'),
          ('env', 'prom', 'cliente, por função|client, per function'), ('v2', 'prom', 'destino, versão inteira|destination, whole version'),
          ('prom', 'flg'), ('prom', 'det', 'port-forward')],
  steps=[('lg env', 'A carga passa pelo sidecar Envoy.|Load goes through the Envoy sidecar.'),
         ('v1 v2', 'Metade vai para a versão atual e metade para o canary.|Half goes to the current version and half to the canary.'),
         ('run v2', 'O runner liga a falha em 10% do dashboard, por 8 minutos.|The runner turns on the fault in 10% of dashboard requests for 8 minutes.'),
         ('prom', 'O Prometheus registra as mesmas requisições pelos dois lados.|Prometheus records the same requests from both sides.'),
         ('flg', 'O Flagger olha a versão inteira e decide promover ou reverter.|Flagger looks at the whole version and decides to promote or roll back.'),
         ('det', 'O detector olha função por função e dispara o alarme.|The detector looks function by function and raises the alarm.')]),
 'kagent-ambiente': dict(h=320, label='Onde cada peça roda|Where each piece runs',
  zones=[(10, 10, 500, 270, 'VM: cluster de nó único|VM: single-node cluster', ''), (610, 10, 280, 270, 'fora do cluster|outside the cluster', '')],
  boxes=[box('plat', 30, 60, 220, 80, 'plataforma de agents|agent platform;controller · UI · ferramentas|controller · UI · tools'),
         box('harn', 270, 60, 220, 80, 'harness;sandbox do agent|agent sandbox'),
         box('pg', 30, 175, 220, 80, 'Postgres;sessões e schedules|sessions and schedules'),
         box('mcp', 270, 175, 220, 80, '10 servidores MCP|10 MCP servers;pods permanentes|long-running pods'),
         box('llm', 630, 60, 240, 80, 'servidor de modelos|model server;GPU de 24 GB, llama.cpp|24 GB GPU, llama.cpp', 'alerta'),
         box('svc', 630, 175, 240, 80, 'serviços internos|internal services;consultados pelas ferramentas|queried by the tools', 'alerta')],
  arrows=[('plat', 'harn'), ('plat', 'pg'), ('harn', 'llm', 'API OpenAI|OpenAI API'), ('harn', 'mcp'), ('mcp', 'svc', 'ferramentas|tools')],
  notes=[(20, 305, 'nó do hipervisor (Proxmox VE)|hypervisor node (Proxmox VE)', 'start')],
  steps=[('plat pg', 'A plataforma guarda sessões e schedules no Postgres.|The platform keeps sessions and schedules in Postgres.'),
         ('harn', 'Cada agent roda num sandbox, o harness.|Each agent runs in a sandbox, the harness.'),
         ('llm', 'O modelo fica fora do cluster, atrás de uma API OpenAI.|The model lives outside the cluster, behind an OpenAI API.'),
         ('mcp svc', 'As ferramentas são servidores MCP que consultam serviços internos.|Tools are MCP servers that query internal services.')]),
 'kagent-estados': dict(h=300, label='O caminho de um pedido, e quem move cada passo|The path of a request, and who moves each step',
  boxes=[box('ped', 10, 100, 130, 70, 'Pedido|Request'), box('pro', 160, 100, 130, 70, 'Pronto para|Ready to;aprovar|approve'),
         box('apr', 310, 100, 130, 70, 'Aprovado|Approved', 'verm'), box('prg', 460, 100, 130, 70, 'In Progress'),
         box('rev', 610, 100, 130, 70, 'Em revisão|In review;(PR)'), box('done', 760, 100, 130, 70, 'Done')],
  arrows=[('ped', 'pro'), ('pro', 'apr'), ('apr', 'prg'), ('prg', 'rev'), ('rev', 'done')], vermelhas=['apr', 'rev'],
  paths=[('M675 170C640 270 130 270 75 172', 'ped', 'PR fechado sem merge, ou falta informação: volta para a fila|PR closed without merge, or info missing: back to the queue', 375, 275)],
  steps=[('pro', 'O agent de triagem escreve a especificação.|The triage agent writes the specification.'),
         ('apr', 'Só eu aprovo.|Only I approve.'),
         ('prg', 'O executor abre o PR.|The executor opens the PR.'),
         ('rev', 'Só eu faço o merge.|Only I merge.'),
         ('done', 'O agent verifica no cluster.|The agent verifies it in the cluster.'),
         ('ped', 'PR fechado sem merge, ou falta informação: o pedido volta para a fila.|PR closed without merge, or info missing: the request goes back to the queue.')]),
 'kagent-executor': dict(h=280, label='O LLM escolhe a ação, o código executa|The LLM picks the action, code runs it',
  boxes=[box('esp', 10, 40, 150, 70, 'espaço livre|free space;>= 500 MB'), box('snap', 190, 40, 150, 70, 'snapshot'),
         box('up', 370, 40, 150, 70, 'upgrade'), box('ver', 550, 40, 150, 70, 'verificação|verification'),
         box('done', 730, 40, 150, 70, 'Done'),
         box('rb', 300, 180, 190, 70, 'rollback automático|automatic rollback;82 s', 'alerta'),
         box('fila', 550, 180, 210, 70, 'volta para a fila|back to the queue;(não reexecuta em laço)|(no retry loop)')],
  arrows=[('esp', 'snap'), ('snap', 'up'), ('up', 'ver'), ('ver', 'done'), ('up', 'rb', 'falhou em 21 s|failed after 21 s'), ('rb', 'fila')],
  steps=[('esp', 'Primeiro, confere se há pelo menos 500 MB livres.|First, it checks for at least 500 MB free.'),
         ('snap', 'Tira um snapshot.|Takes a snapshot.'), ('up', 'Faz o upgrade.|Runs the upgrade.'),
         ('ver done', 'Verifica e, se passar, conclui.|Verifies and, if it passes, finishes.'),
         ('rb', 'No teste real, o upgrade falhou em 21 s e o rollback levou 82 s.|In the real test the upgrade failed after 21 s and rollback took 82 s.'),
         ('fila', 'O item volta para a fila, sem reexecutar em laço.|The item returns to the queue, with no retry loop.')]),
 'multimodelo-ambiente': dict(h=330, label='O hospedeiro e o papel de cada GPU|The host and the role of each GPU',
  zones=[(10, 10, 880, 310, 'Hospedeiro Proxmox|Proxmox host', 'Ryzen 5 5600G · 62 GB · container com as 2 GPUs|Ryzen 5 5600G · 62 GB · container with both GPUs'),
         (30, 75, 410, 225, 'GPU 0 · 16 GB', ''), (460, 75, 410, 225, 'GPU 1 · 16 GB', '')],
  boxes=[box('fb', 55, 120, 360, 80, 'fallback do roteador|router fallback;Qwen3-14B Q4_K_M · 10,4 GB|Qwen3-14B Q4_K_M · 10.4 GB'),
         box('timer', 55, 220, 360, 60, 'timer descarrega modelos ociosos|timer unloads idle models;só alcança o roteador (GPU 0)|only reaches the router (GPU 0)'),
         box('code', 485, 120, 360, 70, 'completação de código|code completion;Qwen2.5-Coder-3B · porta 8083|Qwen2.5-Coder-3B · port 8083', 'alerta'),
         box('emb', 485, 210, 360, 70, 'embeddings do RAG|RAG embeddings;Qwen3-Embedding-0.6B · porta 8084|Qwen3-Embedding-0.6B · port 8084', 'alerta')],
  arrows=[('timer', 'fb')],
  steps=[('fb', 'A GPU 0 guarda o fallback do roteador.|GPU 0 holds the router fallback.'),
         ('timer', 'O timer que descarrega modelos ociosos só alcança essa GPU.|The timer that unloads idle models only reaches this GPU.'),
         ('code', 'Na GPU 1 há um llama-server de completação de código,|GPU 1 runs a llama-server for code completion,'),
         ('code emb', 'e outro de embeddings: dois processos com fila de computação na mesma placa.|and another for embeddings: two processes with compute queues on one card.')]),
 'rag-ambiente': dict(h=430, label='Onde cada peça roda|Where each piece runs',
  zones=[(10, 140, 880, 280, 'Hospedeiro Proxmox VE 8.4.19|Proxmox VE 8.4.19 host', 'Ryzen 5 5600G (12 threads) · 62 GB RAM')],
  boxes=[box('pc', 10, 10, 880, 80, 'PC de trabalho|Work PC;vault de notas (Markdown) · OpenCode v2.2.1 · ferramenta MCP buscar_vault|notes vault (Markdown) · OpenCode v2.2.1 · buscar_vault MCP tool;consulta: embedding + busca|query: embedding + search', 'azul'),
         box('ct', 30, 205, 280, 195, 'Container de serviços|Services container;Qdrant 1.20.0;1024 dim · cosseno|1024 dim · cosine;Syncthing 1.19.2;pasta receive-only|receive-only folder;indexador Python 3.11.2|Python 3.11.2 indexer;timer a cada hora|hourly timer', 'azul'),
         box('g0', 325, 205, 250, 195, 'GPU 0 · 16 GB;modelo de fallback|router fallback;do roteador|model;não participa do RAG|not part of the RAG'),
         box('g1', 590, 205, 280, 195, 'GPU 1 · 16 GB;llama.cpp b216-f12cc6d;HIP · 4 slots · ctx 4096;Qwen3-Embedding-0.6B;Q8_0 (RAG);completação de código|code completion;(fora do RAG)|(not part of the RAG)', 'azul')],
  arrows=[('pc', 'ct', 'LAN'), ('pc', 'g1')],
  steps=[('pc', 'As notas ficam no PC de trabalho, de onde saem as consultas.|Notes live on the work PC, where queries start.'),
         ('ct', 'O container recebe a réplica, indexa a cada hora e guarda os vetores no Qdrant.|The container gets the replica, indexes hourly and stores vectors in Qdrant.'),
         ('g1', 'A GPU 1 gera os embeddings.|GPU 1 produces the embeddings.'),
         ('g0', 'A GPU 0 não participa do RAG.|GPU 0 is not part of the RAG.')]),
 'homelab-ambiente': dict(h=640, label='O ambiente do homelab|The homelab environment',
  zones=[(10, 320, 880, 170, 'VLAN de servidores|Servers VLAN', ''), (10, 505, 880, 125, 'Fora do laboratório|Outside the lab', '')],
  boxes=[box('net', 380, 10, 140, 34, 'Internet', 'tracejado'), box('mk', 320, 64, 260, 56, 'MikroTik RB3011;roteador · VLANs|router · VLANs'),
         box('sw', 160, 145, 260, 56, 'Grandstream GWN7802P;switch gerenciável|managed switch'),
         box('sw10', 480, 145, 260, 56, 'Grandstream GWN7832;12× SFP+ 10 Gb · parado|12× SFP+ 10 Gb · idle', 'tracejado'),
         box('v1', 20, 245, 156, 44, 'móveis|mobile'), box('v2', 196, 245, 156, 44, 'servidores|servers', 'alerta'),
         box('v3', 372, 245, 156, 44, 'administração|management'), box('v4', 548, 245, 156, 44, 'segurança|security'), box('v5', 724, 245, 156, 44, 'IoT'),
         box('na', 25, 355, 200, 120, 'Nó A|Node A;Celeron N4020 · 2 núcleos|Celeron N4020 · 2 cores;4 GB RAM · SSD 120 GB;9 serviços (LXC)|9 services (LXC);ligado 24 horas|on 24/7'),
         box('nb', 240, 355, 200, 120, 'Nó B|Node B;Celeron N4020 · 2 núcleos|Celeron N4020 · 2 cores;4 GB RAM · SSD 480 GB;7 serviços (LXC)|7 services (LXC);ligado 24 horas|on 24/7'),
         box('nc', 455, 347, 225, 136, 'Nó C|Node C;Ryzen 5 5600G · 6 núcleos|Ryzen 5 5600G · 6 cores;64 GB RAM · 2 NVMe 1 TB + SSD;2× RX 9060 XT · 32 GB VRAM;4 LXC + 2 VMs (k0s);nem sempre ligado|not always on', 'alerta'),
         box('nas', 695, 355, 185, 120, 'NAS · UNVR;4 baias · Linux + RAID 1|4 bays · Linux + RAID 1;lento: 2 HDs de 3 TB|slow: 2× 3 TB HDD;rápido: 2 SSDs de 960 GB|fast: 2× 960 GB SSD'),
         box('ws', 25, 540, 310, 80, 'Workstation (desktop);Ryzen 7 7800X3D · RX 7900 XTX 24 GB;Sunshine (jogos) · roteador de modelos|Sunshine (games) · model router', 'tracejado'),
         box('mac', 350, 540, 260, 80, 'MacBook Air (M1, 8 GB);Jellyfin + workstation remota|Jellyfin + remote workstation;tela quebrada|broken screen', 'tracejado'),
         box('moon', 625, 540, 255, 80, 'Cliente Moonlight|Moonlight client;mini PC com Celeron|Celeron mini PC;boot direto em Wayland|boots into Wayland', 'tracejado')],
  arrows=[('net', 'mk'), ('mk', 'sw'), ('mk', 'sw10'), ('sw', 'v1'), ('sw', 'v2'), ('sw', 'v3'), ('sw', 'v4'), ('sw', 'v5')],
  paths=[('M274 289V320', 'na', '', 0, 0)],
  steps=[('net mk', 'A internet entra pelo roteador MikroTik.|The internet comes in through the MikroTik router.'),
         ('sw sw10', 'Dois switches: um em uso e um de 10 Gb parado.|Two switches: one in use and an idle 10 Gb one.'),
         ('v1 v2 v3 v4 v5', 'Cinco VLANs separam os tipos de dispositivo.|Five VLANs separate the device types.'),
         ('v2 na nb nc nas', 'Na VLAN de servidores: três nós e o NAS.|In the servers VLAN: three nodes and the NAS.'),
         ('ws mac moon', 'Fora do laboratório: desktop, MacBook e cliente Moonlight.|Outside the lab: desktop, MacBook and Moonlight client.')]),
 'rag-busca-fluxo': dict(h=300, label='As cinco formas de busca|The five search methods',
  boxes=[box('perg', 10, 95, 110, 70, 'Pergunta|Question'),
         box('m2', 165, 25, 175, 75, 'M2 · Por palavra|M2 · By word;BM25'),
         box('m3', 165, 160, 175, 75, 'M3 · Por significado|M3 · By meaning;vetores|vectors'),
         box('m4', 385, 90, 160, 80, 'M4 · Híbrida|M4 · Hybrid;junta as listas (RRF)|merges the lists (RRF)'),
         box('m5', 590, 90, 160, 80, 'M5 · Reranker;relê e reordena|rereads and reorders', 'alerta'),
         box('m6', 590, 215, 160, 70, 'M6 · Links;segue os wikilinks|follows wikilinks'),
         box('sai', 790, 90, 100, 80, '10 trechos|10 chunks;um por nota|one per note')],
  arrows=[('perg', 'm2'), ('perg', 'm3'), ('m2', 'm4'), ('m3', 'm4'), ('m4', 'm5'), ('m6', 'm5'), ('m5', 'sai')],
  steps=[('perg m2', 'M2 procura trechos com as mesmas palavras da pergunta.|M2 looks for chunks that share words with the question.'),
         ('m3', 'M3 procura trechos com sentido parecido.|M3 looks for chunks with a similar meaning.'),
         ('m4', 'M4 junta as duas listas numa só.|M4 merges the two lists into one.'),
         ('m5', 'M5 relê cada trecho junto com a pergunta e reordena a lista.|M5 rereads each chunk together with the question and reorders the list.'),
         ('m6', 'M6 acrescenta notas ligadas às primeiras e reordena de novo.|M6 adds notes linked to the top ones and reorders again.'),
         ('sai', 'Cada método entrega 10 trechos, um por nota.|Each method delivers 10 chunks, one per note.')]),
}


def t(s, lang):
    p = s.split('|')
    return p[min(lang, len(p) - 1)]


def lines(s, lang):
    """Separa em linhas por ';' e traduz cada uma."""
    return [t(x, lang) for x in s.split(';')]


def render(name, d, lang):
    pid = f'm-{name}-{lang}'
    first, on = {}, {}
    for n, (ids, _) in enumerate(d['steps'], 1):
        for i in ids.split():
            first.setdefault(i, n)
            on.setdefault(i, []).append(str(n))
    B = {b['i']: b for b in d['boxes']}
    assert set(first) <= set(B), (name, set(first) - set(B))

    def attrs(i, src=None):
        a = f' data-on="{" ".join(on[i])}"' if i in on else ''
        frm = max(first.get(i, 1), first.get(src, 1))
        return a + (f' data-from="{frm}"' if frm > 1 else '')

    def txt(x, y, s, cls='s', anchor='middle', extra=''):
        return f'<text class="{cls}" x="{x:.0f}" y="{y:.0f}" text-anchor="{anchor}"{extra}>{escape(s)}</text>'

    o = [f'<svg viewBox="0 0 900 {d["h"]}" role="img" aria-label="{escape(t(d["label"], lang))}" xmlns="http://www.w3.org/2000/svg">'
         f'<defs><marker id="{pid}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L10 5L0 10z" fill="#8C8C8C"/></marker></defs>']
    for x, y, w, h, title, sub in d.get('zones', []):
        o.append(f'<rect class="zona" x="{x}" y="{y}" width="{w}" height="{h}" rx="12"/>' + txt(x + 16, y + 26, t(title, lang), 't', 'start'))
        if sub:
            o.append(txt(x + 16, y + 46, t(sub, lang), 's', 'start'))
    labels = []
    for a in d.get('arrows', []):
        src, dst = B[a[0]], B[a[1]]
        x1, y1 = clip(src, dst)
        x2, y2 = clip(dst, src)
        o.append(f'<path class="seta{" verm" if a[1] in d.get("vermelhas", []) else ""}" d="M{x1:.0f} {y1:.0f}L{x2:.0f} {y2:.0f}" marker-end="url(#{pid})"{attrs(a[1], a[0])}/>')
        if len(a) > 2:
            labels.append(txt((x1 + x2) / 2, (y1 + y2) / 2 - 4, t(a[2], lang), 's rotulo', extra=attrs(a[1], a[0])))
    for path, dst, label, lx, ly in d.get('paths', []):
        o.append(f'<path class="seta" d="{path}" marker-end="url(#{pid})"{attrs(dst)}/>')
        if label:
            labels.append(txt(lx, ly, t(label, lang), 's rotulo', extra=attrs(dst)))
    for b in d['boxes']:
        ls = lines(b['text'], lang)
        top = b['y'] + b['h'] / 2 - (len(ls) - 1) * 9 + 5
        o.append(f'<g class="cx {b["cls"]}"{attrs(b["i"])}><rect x="{b["x"]}" y="{b["y"]}" width="{b["w"]}" height="{b["h"]}" rx="9"/>'
                 + ''.join(txt(b['x'] + b['w'] / 2, top + k * 18, s, 't' if k == 0 else 's') for k, s in enumerate(ls)) + '</g>')
    o += labels
    for n in d.get('notes', []):
        o.append(txt(n[0], n[1], t(n[2], lang), 's', n[3] if len(n) > 3 else 'middle'))
    return ''.join(o) + '</svg>\n'


POSTS = {
 'calibrar-ambiente': ('2026-10-30-calibrar-sinais-roteamento', 'calibrar-sinais-roteamento/ambiente'),
 'flagger-ambiente': ('2026-11-08-flagger-real-detector-por-feature', 'flagger-real-detector-por-feature/ambiente'),
 'flagger-arquitetura': ('2026-11-08-flagger-real-detector-por-feature', 'flagger-real-detector-por-feature/arquitetura'),
 'kagent-ambiente': ('2026-12-05-kagent-kubernetes-self-hosted', 'kagent-kubernetes-self-hosted/ambiente'),
 'kagent-estados': ('2026-12-05-kagent-kubernetes-self-hosted', 'kagent-kubernetes-self-hosted/estados'),
 'kagent-executor': ('2026-12-05-kagent-kubernetes-self-hosted', 'kagent-kubernetes-self-hosted/executor'),
 'multimodelo-ambiente': ('2026-10-29-multimodelo-duas-gpus', 'multimodelo-duas-gpus/ambiente'),
 'rag-ambiente': ('2026-10-29-rag-homelab-visibilidade', 'rag-homelab-visibilidade/ambiente'),
 'homelab-ambiente': ('2026-11-13-homelab-apresentacao', 'homelab-apresentacao/ambiente'),
 'rag-busca-fluxo': ('2026-12-31-rag-qual-busca-recupera-melhor', 'rag-comparativo/fluxo'),
}


def wire(name, lang, code):
    """Troca o <img> do diagrama no post pelo SVG animado; mantém legenda e numeração."""
    import re
    post, img = POSTS[name]
    path = f'_posts/{post}-{code}.md'
    s = open(path).read()
    steps = ''.join(f'<li>{escape(t(c, lang))}</li>\n' for _, c in D[name]['steps'])
    new = (f'<div class="anim-palco">\n{{% include diagramas/{name}-{code}.svg %}}\n</div>\n'
           f'<ol class="anim-passos">\n{steps}</ol>')
    pat = re.compile(r'<figure class="fig([^"]*)">\n<img [^\n]*/assets/img/' + re.escape(img) + f'-{code}' + r'\.svg[^\n]*')
    s, n = pat.subn(lambda m: f'<figure class="fig{m[1]} anim" tabindex="0">\n' + new, s)
    if n:
        open(path, 'w').write(s)
    else:
        assert f'diagramas/{name}-{code}.svg' in s, (path, name)


for name, d in D.items():
    for lang, code in enumerate(('pt', 'en')):
        open(f'{OUT}{name}-{code}.svg', 'w').write(render(name, d, lang))
        wire(name, lang, code)
print('ok', len(D), 'diagramas x 2 idiomas')
