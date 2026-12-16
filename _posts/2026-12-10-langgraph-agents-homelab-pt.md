---
title: "LangGraph no lugar de agents: tirei a máquina de estados do prompt em três automações do homelab"
lang: pt-BR
permalink: /pt/2026/12/10/langgraph-agents-homelab/
description: "Três automações do meu homelab deixaram de ser agents e viraram grafos do LangGraph: o código escolhe as ferramentas, o estado é durável e o fluxo para para eu aprovar. O que melhorou, o que quebrou e por que ainda não é orientado a eventos."
image: /assets/img/langgraph-agents-homelab/cover-pt.png
---

*[Read in English]({{ "/en/2026/12/10/langgraph-agents-homelab/" | relative_url }})*

<p class="status"><span class="pill">Série AGENTS · post 9 (LangGraph)</span> <span>LangGraph 1.3 · kagent 1.0.0 · trabalho de 10 de dezembro de 2026</span></p>

<p class="lead">Meu homelab tem vinte agents de LLM, e cada um guarda a própria máquina de estados dentro do prompt, em passos numerados. Reescrevi três deles como grafos do LangGraph, e no caminho eles deixaram de ser agents: quem escolhe as ferramentas agora é o código, e o modelo só escreve texto. O maior ganho foi a ordem dos passos parar de depender de o modelo obedecer.</p>

<div class="key" markdown="1">
**Em resumo**

- Antes era assim: um agendamento acorda o agent, e um prompt de seis passos diz o que ele deve fazer. Quando a execução termina, não sobra nada.
- Nos grafos, quem chama as ferramentas é o código. O resumo diário passou a consultar dez fontes ao mesmo tempo, e uma fonte que falha não derruba as outras.
- A triagem ganhou um nó crítico: uma segunda chamada ao modelo revisa a especificação antes de publicar. Na estreia, barrou o próprio texto com "isto não é uma especificação, é uma lista de perguntas".
- O estado agora fica no Postgres. Apaguei o pod no meio de uma execução; o pod novo continuou de onde parou, com a pergunta pendente no lugar.
- No primeiro dia, a automação de capacidade abriu um item dizendo que um contêiner encheria em sete dias. Erro meu: a métrica vai a zero quando o host está desligado, e a derivada leu isso como crescimento.
- **Ainda não é orientado a eventos.** Os três fluxos rodam por agendamento. O que mudou foi o pré-requisito, não o gatilho.
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">3 de 20</div><div class="tile-label">automações reescritas como grafo; os outros 17 seguem agents</div></div>
<div class="tile"><div class="tile-value">10/10</div><div class="tile-label">fontes coletadas em paralelo no resumo diário</div></div>
<div class="tile foco"><div class="tile-value">1</div><div class="tile-label">item falso aberto por erro de cálculo meu, no primeiro dia</div></div>
<div class="tile neutro"><div class="tile-value">0</div><div class="tile-label">erros ao restaurar os dois bancos a partir do backup</div></div>
</div>

* TOC
{:toc}

## O problema não era o modelo, era onde a decisão estava

O laboratório tem Proxmox, dois clusters Kubernetes pequenos e o kagent, que acorda sessões de LLM na hora marcada. Os agents conversam com o Plane, uma ferramenta open source de gestão de tarefas que serve ao mesmo tempo de fila e de interface comigo, e com alguns servidores MCP que oferecem as ferramentas: consultar métricas, ler o repositório, abrir pull request, checar contêineres.

Funcionava bem. O incômodo era de outra ordem: **qualquer trabalho com mais de dois passos virava um parágrafo de instruções**. A triagem de pedidos, por exemplo, tinha seis passos numerados no prompt, e o primeiro deles servia para fechar o ciclo da execução anterior. Se o modelo pulasse esse passo, não acontecia nada. Sem erro, sem log vermelho. Só um pedido parado para sempre.

Daí vinham três problemas:

1. **Não dava para retomar.** Se a sessão era interrompida no meio, o item ficava travado. Uma hora depois, outra automação percebia e empurrava o item para um estado de espera.
2. **O estado era remontado toda vez.** Como só o Plane sabia a situação de cada item, cada execução relia os comentários para descobrir onde tinha parado. Isso gasta contexto, e meu modelo local tem pouco para gastar.
3. **Ninguém revisava nada.** O que o modelo escrevia ia direto para o item.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/antes-depois-pt.svg %}
</div>
<ol class="anim-passos">
<li>Antes: o agendamento acorda o agent, e um prompt de seis passos diz o que fazer.</li>
<li>O único estado fica no Plane. Se o modelo pula um passo, o pedido fica parado sem erro.</li>
<li>Depois: cada passo vira um nó, e o código chama as ferramentas.</li>
<li>O modelo redige, e um segundo nó critica. Se reprovar, volta no máximo duas vezes.</li>
<li>Faltou informação: o fluxo pausa e grava o checkpoint no Postgres.</li>
<li>Aprovado: o resultado é publicado no Plane, que vira só a interface humana.</li>
</ol>
<figcaption>Figura 1. O que mudou de lugar: a máquina de estados saiu do prompt e foi para o código.</figcaption>
</figure>

## Quem escolhe a ferramenta agora é o código

Essa é a mudança que puxa todas as outras.

Num agent, o modelo recebe a lista de ferramentas e decide quais chamar, em que ordem e com quais argumentos. É flexível, e é justamente aí que um modelo local tropeça: escolhe a ferramenta errada, troca a ordem dos passos, ou pede dado demais e estoura o contexto.

No grafo isso não é decisão do modelo. O nó que coleta os dados do resumo diário dispara dez consultas ao mesmo tempo — oito métricas, uma busca nos logs das últimas 24 horas e a lista de alertas em aberto. Cada consulta falha por conta própria: o que não respondeu entra numa lista de falhas, e o texto final avisa que aquele dado não existe. O modelo só é chamado no fim, com um JSON compacto e um formato de saída fixo.

Vale comparar os dois textos para o mesmo relatório. O agent enchia a seção de lacunas: "não foi possível obter comparativo", "serviço indisponível". O grafo escreveu "Sem dados: nada", porque coletou tudo mesmo. A diferença não está na escrita, está na coleta.

A automação de capacidade leva a ideia mais longe: uso atual, taxa de crescimento por dia e dias até o limite são calculados em Python, e o modelo recebe os números prontos só para montar a tabela. Pedir projeção a um LLM é o jeito mais barato de conseguir um número errado com cara de certeza.

## O nó crítico, que lê o que o modelo acabou de escrever

A triagem ficou com esta forma:

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/triagem-pt.svg %}
</div>
<ol class="anim-passos">
<li>O fluxo pega um pedido e coleta o contexto em paralelo.</li>
<li>Um nó especificar pede o texto ao modelo.</li>
<li>Uma segunda chamada, com outro prompt, critica o que foi escrito.</li>
<li>Veredito “refazer”: volta um nó, no máximo duas vezes.</li>
<li>Veredito “ok”: publica a especificação.</li>
<li>Veredito “falta_info”: o fluxo pergunta em vez de inventar.</li>
</ol>
<figcaption>Figura 2. A triagem: pegar → contexto → especificar → criticar → publicar, refazer ou perguntar.</figcaption>
</figure>

O nó `criticar` é uma segunda chamada ao modelo, com outro prompt. Ele recebe o pedido, o contexto disponível e a especificação recém-escrita, e responde em JSON: `ok`, `refazer` ou `falta_info`, junto com a lista de problemas. Se vier `refazer`, o fluxo volta para o nó anterior, no máximo duas vezes — o limite é um contador no estado, não um pedido no prompt torcendo para o modelo se comportar.

Na primeira execução de verdade, o crítico reprovou a especificação que o próprio fluxo tinha escrito:

> "Não é uma especificação: é uma lista de perguntas. Não há entregável definido (arquivos, caminho no repositório, nome da regra, severidade), nem critério de aceite — quem fosse executar teria que adivinhar tudo."

Antes, esse texto teria ido direto para o item.

## A pausa que sobrevive ao pod

Quando falta uma informação que só eu posso dar, o fluxo não falha nem inventa: ele para. O `interrupt()` do LangGraph grava o checkpoint e devolve a pergunta. Depois que eu respondo, a execução continua do mesmo ponto, com todo o contexto que já tinha sido coletado.

Testei do jeito mais bruto que consegui: rodei até a pausa, **apaguei o pod**, esperei o novo subir e consultei o estado. A pergunta pendente estava lá, e a resposta levou a execução até o fim pelo caminho certo.

No fluxo agendado eu desliguei esse comportamento de propósito. As perguntas ficam no Plane e o item volta sozinho na rodada seguinte, depois que eu respondo. Se cada rodada agendada deixasse uma execução suspensa, eu só teria trocado um problema por outro.

## A plataforma que precisou vir antes

Nada disso funciona sem um lugar para guardar estado. A ordem foi: armazenamento dinâmico, registry de imagens, Postgres gerenciado pelo CloudNativePG, object store com S3 self-hosted, backup. O primeiro grafo só veio depois.

<figure class="anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/arquitetura-pt.svg %}
</div>
<ol class="anim-passos">
<li>Os CronJobs chamam o serviço por HTTP. O webhook ainda é próximo passo.</li>
<li>Os grafos chamam os MCPs que já existiam.</li>
<li>O modelo local só entra para redigir.</li>
<li>O kagent continua de pé, agora como cliente MCP dos fluxos.</li>
<li>O estado vai para o Postgres gerenciado pelo CloudNativePG.</li>
<li>O backup do banco vai para o object store S3.</li>
<li>As imagens saem do registry local, e cada nó do grafo gera um span.</li>
</ol>
<figcaption>Figura 3. Arquitetura. O que é novo fica embaixo; o que já existia, à direita.</figcaption>
</figure>

Três escolhas que vale explicar.

**Não usei o modo "BYO" do kagent.** Ele até aceita que você traga a própria imagem, mas essa imagem precisa falar um protocolo interno, sem documentação pública, e rodar dentro do runtime dele. Isso prenderia o serviço a um componente que não vai existir em outros ambientes. Preferi **expor os fluxos como um servidor MCP**: qualquer agent consegue acionar um grafo e, se o kagent sumir amanhã, o serviço continua de pé.

**O build acontece dentro do cluster.** Um Job monta a imagem e envia para um registry OCI local. Além de não exigir configuração insegura na minha máquina, é o mesmo caminho que um CI usaria.

**Endereço nenhum no código.** Registry, banco e MCP vêm todos de variável de ambiente. O chart do Helm se recusa a renderizar sem uma tag de imagem explícita, então `latest` é impossível, e não apenas desaconselhado.

## O que deu errado

A seção mais útil deste texto.

| Sintoma | Causa | Correção |
|---|---|---|
| Item falso: "contêiner enche em 6,7 dias", com o uso parado havia seis dias | O exportador publica **zero** quando o host está desligado, e a derivada entendeu a volta de zero para o valor real como crescimento | A taxa passou a sair de uma subconsulta que descarta amostras ≤ 0, com no mínimo 24 amostras na janela |
| O crítico chamou de "dado inventado" um fato que eu tinha acabado de informar | A resposta humana não chegava ao prompt do crítico | A resposta entra no prompt, marcada como fato |
| O grafo dizia "nenhum pedido" com a fila cheia | A ferramenta devolve o objeto na raiz do JSON, sem o envelope que eu esperava, e eu lia a chave errada | Criei um endpoint de introspecção para olhar o MCP em vez de adivinhar o formato |
| Um servidor MCP respondia só "erro no servidor" | Faltava o cabeçalho de autorização, e a mensagem não dizia isso | Suporte a token por servidor, via variável de ambiente |
| A imagem saiu sem o código novo, mesmo com o build concluído | O arquivo com o contexto de build é gerenciado por GitOps com auto-correção, então minha alteração local era revertida em segundos | Sequência fixa: gerar, commitar, sincronizar e só então construir |
| O registry recusava o envio com "manifest invalid" | O registry só aceita o formato de mídia OCI, e o BuildKit enviava o formato antigo | Uma opção a mais no comando de build |
| Nenhum registry privado funcionava no cluster | Uma configuração do runtime de contêiner usava a chave em *camelCase*, e o runtime ignorava **sem avisar** | Chave correta, em *snake_case* |

A primeira linha é a que mais ensina. O fluxo "funcionou": coletou os dados, fez a conta, escreveu um texto convincente e abriu o item no lugar certo. Só que a conclusão era falsa. **Projetar em cima de uma série com buracos é o jeito mais fácil de uma automação disciplinada produzir bobagem com aparência de rigor.** Agora cada alvo carrega a contagem de amostras junto, para eu conseguir auditar.

## Backup: testei a restauração, não só o backup

Com estado real se acumulando, backup sem restauração testada é fé, não garantia. Testei os dois caminhos.

No banco dos checkpoints, criei um cluster novo a partir do object store, sem encostar no original. Subiu saudável em uns dois minutos, com os mesmos identificadores de execução que eu já conhecia — faltando só o que aconteceu depois do backup, como era de esperar.

No banco do kagent, restaurei o dump mais recente num banco descartável. Zero erros, e as tabelas que importam (definições de agents e agendamentos) com a mesma contagem da origem.

Errei duas vezes aqui. Contei as tabelas só no schema padrão e vi **zero**, quando elas moram em outros dois schemas. Depois chutei nomes de tabela no plural, e eles eram singulares. Os dois chutes produziram "falhas" que pareciam problema de backup e não eram.

## Então virou orientado a eventos?

**Não, e não vale vender isso como pronto.** Os três fluxos continuam saindo do relógio: um de manhã, um por semana, um de hora em hora no horário comercial. O gatilho é um Job que faz uma requisição HTTP para o serviço.

O que mudou foi o pré-requisito. Enquanto a execução não tem onde guardar estado, agendamento é a única opção viável: sem retomada, não dá para reagir no meio do caminho, só recomeçar do zero. Com o estado guardado por chave de trabalho, o gatilho vira detalhe. Um webhook de alerta, o merge de um pull request ou uma resposta minha no Plane podem acionar o mesmo grafo, inclusive continuando uma execução que ficou parada.

A distância entre "roda às 7h30" e "roda quando o alerta dispara" passou a ser uma linha de configuração. Mas, por enquanto, ainda é o relógio que manda.

## Limites

- Isto é um **laboratório em casa**, não produção. Um nó por cluster, modelo local, carga baixa.
- Não é um benchmark. Não fiz comparação controlada de qualidade entre agent e grafo; o que tenho são execuções lado a lado do mesmo fluxo, lidas por mim.
- Quando escrevi, o histórico real de métricas tinha 6,3 dias. Toda projeção de capacidade saiu marcada como confiança baixa, e com razão.
- Reescrevi 3 das 20 automações. As de uso eventual e as automações determinísticas, sem LLM, continuam como estão: grafo não acrescenta nada a um script de um passo que já é idempotente.
- Um dia de trabalho não diz nada sobre manutenção. Volto ao assunto depois de algumas semanas rodando.

## Referências

1. LangGraph — documentação de *persistence* e *human-in-the-loop*. <https://docs.langchain.com/oss/python/langgraph/interrupts> — embasa o uso de `interrupt()` e da retomada com checkpointer e identificador de execução.
2. LangGraph — *add memory* e checkpointer Postgres. <https://docs.langchain.com/oss/python/langgraph/add-memory> — embasa a escolha do Postgres para guardar checkpoints e a separação da migração de schema.
3. LangChain v1.4, notas de versão — suporte a MCP embutido, no lugar do pacote de adaptadores. <https://docs.langchain.com/oss/python/releases/changelog> — embasa a forma como os MCPs existentes foram reaproveitados.
4. CloudNativePG — documentação de backup e recuperação. <https://cloudnative-pg.io/documentation/> — embasa a recuperação em cluster novo e o aviso de descontinuação da integração nativa com object store.
5. Model Context Protocol — especificação. <https://modelcontextprotocol.io/> — embasa a decisão de expor os fluxos como servidor MCP em vez de adotar um contrato fechado.

---

**Mario Menezes** — infraestrutura, Kubernetes e service mesh. Comentários, dúvidas ou correções: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
