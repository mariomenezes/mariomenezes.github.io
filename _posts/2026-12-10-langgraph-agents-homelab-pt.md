---
title: "Tirei a máquina de estados do prompt: migrando agents de homelab para LangGraph"
lang: pt-BR
permalink: /pt/2026/12/10/langgraph-agents-homelab/
description: "Três fluxos de automação que viviam dentro de um prompt viraram grafos com estado durável, revisão automática e parada para aprovação humana. O que melhorou, o que quebrou e o que ainda não é orientado a eventos."
image: /assets/img/langgraph-agents-homelab/cover-pt.png
---

*[Read in English]({{ "/en/2026/12/10/langgraph-agents-homelab/" | relative_url }})*

<p class="status"><span class="pill">Série AGENTS · post 9 (LangGraph)</span> <span>LangGraph 1.3 · kagent 1.0.0 · trabalho de 10 de dezembro de 2026</span></p>

<p class="lead">Meu homelab tinha vinte agents de LLM, e cada um guardava a própria máquina de estados dentro do prompt, escrita como instruções em linguagem natural. Migrei três deles para grafos de LangGraph em um dia. O ganho não foi o texto gerado ficar melhor: foi a ordem dos passos parar de depender de o modelo obedecer.</p>

<div class="key" markdown="1">
**Em resumo**

- A automação funcionava assim: um agendamento dispara um agent, e um prompt de seis passos diz o que ele deve fazer. Nenhum estado sobrevive de uma execução para a outra.
- Nos grafos, a coleta de dados virou **código paralelo** e o LLM ficou só com a redação. Um dos fluxos passou a consultar dez fontes de uma vez, com falha isolada por fonte.
- O fluxo de triagem ganhou um **nó crítico**: uma segunda chamada ao modelo revisa a especificação antes de publicar. Ele barrou a primeira versão com "isto não é uma especificação, é uma lista de perguntas".
- Estado durável em Postgres: apaguei o pod no meio de uma execução e a nova instância retomou do mesmo ponto, com a pergunta pendente intacta.
- O fluxo de capacidade, no primeiro dia, abriu um item falso dizendo que um contêiner encheria em sete dias. A culpa era minha: a métrica vira zero quando o host está desligado, e a derivada leu isso como crescimento.
- **Ainda não é orientado a eventos.** Os três fluxos rodam por agendamento. O estado durável é o que torna o próximo passo possível, não o passo em si.
</div>

<div class="tiles" markdown="1">
<div class="tile" markdown="1">**3 de 20** fluxos migrados<br><small>os outros 17 seguem como agents</small></div>
<div class="tile" markdown="1">**10/10** fontes coletadas em paralelo<br><small>resumo diário de saúde</small></div>
<div class="tile foco" markdown="1">**1** item falso aberto<br><small>erro de cálculo no 1º dia</small></div>
<div class="tile neutro" markdown="1">**0** erros na restauração<br><small>backup testado de ponta a ponta</small></div>
</div>

* TOC
{:toc}

## O problema não era o modelo, era onde a lógica morava

O laboratório roda Proxmox, dois clusters Kubernetes pequenos e o kagent, que dispara sessões de LLM por agendamento. Os agents conversam com o Plane, uma ferramenta open source de gestão de tarefas que funciona como fila e interface humana, e com um conjunto de servidores MCP que expõem ferramentas: consultar métricas, ler o repositório, abrir pull request, checar contêineres.

Funcionava. O incômodo era estrutural: **todo fluxo de trabalho com mais de dois passos virava um parágrafo de instruções**. O agent de triagem de pedidos, por exemplo, tinha um prompt com seis passos numerados, incluindo um "passo zero" que fechava o ciclo da execução anterior. Se o modelo pulasse o passo zero, nada acontecia — nenhum erro, nenhum log vermelho. Só um pedido que ficava parado para sempre.

Três consequências práticas:

1. **Sem retomada.** Sessão interrompida no meio deixava o item travado. Outro processo detectava isso depois de uma hora e movia o item para um estado de espera.
2. **Estado reconstruído toda vez.** Como só o Plane guardava a situação, cada execução relia comentários para descobrir onde estava. Isso consome contexto — e o modelo local tem pouco contexto disponível.
3. **Nenhuma revisão.** O que o modelo escrevia ia direto para o item. Não havia uma segunda opinião antes de publicar.

![Antes e depois: à esquerda, um agent com seis passos descritos em texto dentro do prompt; à direita, um grafo com nós separados, MCPs chamados por código e estado em checkpointer]({{ "/assets/img/langgraph-agents-homelab/antes-depois-pt.svg" | relative_url }})
*Figura 1. O que mudou de lugar. À esquerda, a máquina de estados vive no prompt e o único estado é o Plane. À direita, cada passo é um nó, as ferramentas são chamadas pelo código e o estado tem onde ficar.*

## A inversão: o LLM deixou de escolher ferramenta

Esta é a mudança que explica quase todo o resto.

No modelo de agent, o LLM recebe uma lista de ferramentas e decide quais chamar, em que ordem, com quais argumentos. É flexível e é exatamente onde as coisas dão errado com um modelo local: ele escolhe a ferramenta errada, inverte a ordem, ou pede dados demais e estoura o contexto.

Nos grafos, **o código chama as ferramentas**. O nó de coleta do resumo diário dispara dez consultas em paralelo — oito métricas, uma busca de logs de 24 horas e a lista de itens de alerta em aberto — com cada fonte falhando isoladamente. O que falha vai para uma lista `falhas` que o texto final reporta como "sem dados". O LLM entra uma vez, no fim, recebendo um JSON compacto e um formato fixo de saída.

Comparando com o texto que o agent produzia para o mesmo relatório: o agent listava várias lacunas ("não foi possível obter comparativo", "serviço indisponível"). O grafo escreveu "Sem dados: nada" — porque de fato coletou tudo. A diferença não é eloquência, é cobertura.

O mesmo princípio, levado ao extremo, aparece no fluxo de capacidade: ele calcula uso atual, taxa de crescimento por dia e dias até o limite **em Python**, e entrega os números prontos para o modelo só montar a tabela. Pedir projeção a um LLM é a forma mais barata de obter um número errado com aparência de certeza.

## O nó crítico: uma segunda opinião antes de publicar

O fluxo de triagem ficou assim:

```
pegar → contexto (paralelo) → especificar → criticar → { publicar | refazer | perguntar }
```

O nó `criticar` é uma segunda chamada ao modelo, com um prompt diferente, que recebe o pedido, o contexto disponível e a especificação recém-escrita. Ele devolve JSON: `ok`, `refazer` ou `falta_info`, mais a lista de problemas. Se for `refazer`, a aresta condicional volta para `especificar` — com um contador no estado, limitado a duas voltas. O limite é uma linha de código, não um pedido no prompt torcendo para o modelo obedecer.

Na primeira execução real, o crítico vetou a própria especificação do fluxo:

> "Não é uma especificação: é uma lista de perguntas. Não há entregável definido (arquivos, caminho no repo, nome da regra, severidade), nem critério de aceite — um executor teria que adivinhar tudo."

Esse tipo de revisão simplesmente não existia antes.

## O `interrupt`: a pausa que sobrevive ao pod

Quando falta informação que só o humano pode dar, o fluxo não falha nem inventa: ele **para**. O `interrupt()` do LangGraph grava o checkpoint e devolve a pergunta. A resposta chega depois e a execução continua do mesmo ponto, com todo o contexto já coletado.

Testei do jeito mais bruto possível: iniciei um fluxo até a pausa, **apaguei o pod**, esperei o novo subir e consultei o estado. A pergunta pendente estava lá, e a resposta levou a execução até o fim pelo ramo correto.

Para o fluxo que roda agendado eu desliguei o `interrupt`, de propósito: as perguntas ficam no Plane e o item volta naturalmente na próxima rodada quando o humano responde. Deixar execuções suspensas a cada rodada agendada seria trocar um problema por outro.

## A plataforma que precisou existir antes

Nada disso funciona sem um lugar para guardar estado. A sequência foi: armazenamento dinâmico, registry de imagens, Postgres com CloudNativePG, object store (S3 self-hosted), backup — e só então o primeiro grafo.

![Arquitetura: gatilhos por tempo, o serviço de fluxos no centro, os MCPs e o LLM local reaproveitados à direita, e a plataforma nova embaixo]({{ "/assets/img/langgraph-agents-homelab/arquitetura-pt.svg" | relative_url }})
*Figura 2. O que é novo (embaixo) e o que foi reaproveitado (à direita). O kagent continua existindo — virou cliente dos fluxos.*

Três decisões que valem explicar:

**Nada de agent "BYO".** O kagent até oferece um modo de trazer sua própria imagem, mas ela precisa implementar um contrato interno, não documentado, e rodar sob o runtime dele. Isso amarraria o serviço a um componente que não vai existir em outros ambientes. Em vez disso, **expus os fluxos como um servidor MCP**: qualquer agent pode acionar um grafo, e o serviço continua rodando sozinho se o kagent sumir.

**Build dentro do cluster.** A imagem é construída por um Job no próprio cluster e enviada para um registry OCI local (Zot). Além de não exigir configuração insegura na minha máquina, é o mesmo caminho que um CI faria.

**Configuração só por ambiente.** Nenhum endereço de registry, banco ou MCP aparece no código. O chart do Helm recusa subir sem uma tag de imagem explícita — `latest` é proibido por construção, não por disciplina.

## O que deu errado

Esta é a seção mais útil do texto.

| Sintoma | Causa | Correção |
|---|---|---|
| Item falso: "contêiner enche em 6,7 dias", sendo que o uso estava parado há seis dias | O exportador publica **zero** quando o host está desligado; a derivada leu a subida de zero para o valor real como crescimento | Taxa calculada sobre uma subconsulta que descarta amostras ≤ 0, com mínimo de 24 amostras na janela |
| O crítico acusou de "dado inventado" um fato que o humano acabara de fornecer | O prompt do crítico não recebia a resposta humana | A resposta entra no prompt, marcada explicitamente como fato |
| O grafo dizia "nenhum pedido" com a fila cheia | A ferramenta devolve o objeto na raiz do JSON, sem o envelope que eu esperava; eu lia a chave errada | Criei um endpoint de introspecção para inspecionar MCPs em vez de adivinhar formatos |
| Um servidor MCP respondia só "erro no servidor" | Faltava cabeçalho de autorização; a mensagem não dizia isso | Suporte a token por servidor, via variável de ambiente |
| A imagem saiu sem o código novo, embora o build tivesse rodado | O arquivo de contexto de build é gerenciado por GitOps com auto-correção: minha alteração local era revertida em segundos | Passo fixo: gerar, commitar, sincronizar, só então construir |
| Registry recusava o push com "manifest invalid" | O registry escolhido só aceita o formato de mídia OCI; o BuildKit enviava o formato antigo | Uma opção no comando de build |
| Nenhum registry privado funcionava no cluster | Uma configuração do runtime de contêiner usava a chave em *camelCase*; o runtime ignorava **em silêncio** | Chave correta em *snake_case* |

O primeiro item é o mais instrutivo. O fluxo "funcionou": coletou, calculou, escreveu um texto convincente e abriu um item no lugar certo. Só que a conclusão era falsa. **Projeção sobre série com lacunas é a forma mais fácil de uma automação que se comporta bem produzir lixo com aparência de rigor.** Hoje cada alvo carrega a contagem de amostras no estado, para ser possível auditar.

## Backup: testei a restauração, não só o backup

Com estado real acumulando, backup sem restauração testada é uma crença, não uma garantia. Testei os dois caminhos:

- **Banco dos checkpoints:** criei um cluster novo a partir do object store, sem tocar no original. Subiu saudável em cerca de dois minutos, com os mesmos identificadores de execução que eu conhecia — exceto pelas execuções posteriores ao backup, como esperado.
- **Banco do kagent:** restaurei o dump mais recente num banco descartável. Zero erros, e as tabelas que importam (definições de agents e agendamentos) com contagem idêntica.

Dois erros meus no caminho: contei tabelas só no schema padrão e vi **zero** — elas moram em outros dois schemas; e chutei nomes de tabela no plural quando eram singulares. Os dois chutes produziram "falhas" que pareciam problema de backup e não eram.

## Então é orientado a eventos?

**Não, e é importante não vender isso como pronto.** Os três fluxos continuam disparados por agendamento: um de manhã, um semanal, um de hora em hora na janela comercial. O gatilho é um Job que faz uma requisição HTTP para o serviço.

O que mudou foi o **pré-requisito**. Automação por agendamento é a única opção quando a execução não tem onde guardar estado: se não dá para retomar, não dá para reagir a um evento no meio do caminho — só recomeçar do zero. Com estado durável por chave de trabalho, o gatilho vira detalhe: um webhook de alerta, um merge de pull request ou uma resposta no Plane podem acionar o mesmo grafo, inclusive retomando uma execução parada.

A diferença entre "roda às 7h30" e "roda quando o alerta dispara" passa a ser uma linha de configuração, não um redesenho. Mas, hoje, ainda é agendamento.

## Limites

- Isto é um **laboratório doméstico**, não produção. Um nó por cluster, modelo de LLM local, carga baixa.
- Não é um benchmark: não há comparação controlada de qualidade entre o agent e o grafo. O que há são execuções lado a lado do mesmo fluxo, lidas por mim.
- A janela real de histórico de métricas era de 6,3 dias quando escrevi. Toda projeção de capacidade saiu marcada como confiança baixa — corretamente.
- Migrei 3 de 20 fluxos. Os de uso eventual e as automações determinísticas (sem LLM) continuam como estão, de propósito: grafo não agrega nada a um script idempotente de um passo.
- Um dia de trabalho não diz nada sobre manutenção. Volto ao tema quando tiver semanas de operação.

## Referências

1. LangGraph — documentação de *persistence* e *human-in-the-loop*. <https://docs.langchain.com/oss/python/langgraph/interrupts> — embasa o uso de `interrupt()`/retomada com checkpointer e identificador de execução.
2. LangGraph — *add memory* / checkpointer Postgres. <https://docs.langchain.com/oss/python/langgraph/add-memory> — embasa a escolha de Postgres como armazenamento de checkpoints e a separação da migração de schema.
3. LangChain v1.4 changelog — suporte a MCP embutido, substituindo o pacote de adaptadores. <https://docs.langchain.com/oss/python/releases/changelog> — embasa a forma como os MCPs existentes foram reaproveitados.
4. CloudNativePG — documentação de backup e recuperação. <https://cloudnative-pg.io/documentation/> — embasa a recuperação em cluster novo e o aviso de descontinuação da integração nativa com object store.
5. Model Context Protocol — especificação. <https://modelcontextprotocol.io/> — embasa a decisão de expor os fluxos como servidor MCP em vez de adotar um contrato proprietário.

---

**Mario Menezes** — infraestrutura, Kubernetes e service mesh. Comentários, dúvidas ou correções: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
