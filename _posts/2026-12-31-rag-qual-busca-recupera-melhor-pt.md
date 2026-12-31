---
title: "RAG nas minhas notas: o reranker pôs a nota certa em primeiro mais vezes, e seguir links não ajudou"
lang: pt-BR
permalink: /pt/2026/12/31/rag-qual-busca-recupera-melhor/
description: "Cinco formas de buscar em 78 notas de um homelab, medidas com 73 perguntas: BM25, vetorial, híbrida, híbrida com reranker e com wikilinks. O que cada etapa trouxe, com intervalos, e o que não dá para afirmar."
resumo: "BM25, vetorial, híbrida, reranker e links, medidos com 73 perguntas sobre 78 notas. O reranker melhorou o topo da lista; links só dobraram a latência."
image: /assets/img/rag-comparativo/capa-post1-pt.png
---

*[Read in English]({{ "/en/2026/12/31/rag-qual-busca-recupera-melhor/" | relative_url }})*

<p class="status"><span class="pill">Laboratório</span> <span>Parte 1 de 2 · medições de 30 de dezembro de 2026 · números preliminares, ver <a href="#limites">limites</a></span></p>

<p class="lead">Se você vai montar um RAG sobre as suas notas, qual busca usar? Medi cinco, com as mesmas 73 perguntas. A busca híbrida com reranker trouxe a nota certa em primeiro lugar em 66% das perguntas, contra 41% da busca por palavra. Seguir os links entre as notas não trouxe ganho.</p>

<div class="key" markdown="1">
**Em resumo**

- **O reranker melhorou o topo da lista:** 14 pontos a mais de acerto em primeiro lugar que a híbrida sem ele (intervalo de 1 a 26).
- **Entre as 10 notas entregues, o ganho do reranker sobre a híbrida não ficou demonstrado:** 4 pontos, com intervalo que inclui zero.
- **Juntar palavra e significado não superou só significado** de forma demonstrável nesta amostra.
- **Entregar um trecho por nota**, em vez dos 10 melhores trechos, trouxe 7 pontos de recall ao método escolhido, sem custo.
- **Seguir wikilinks** não mudou o resultado e mais que dobrou a latência.
</div>

<div class="tiles">
<div class="tile foco"><div class="tile-value">66%</div><div class="tile-label">das 73 perguntas com a nota certa em 1º lugar, com híbrida + reranker</div></div>
<div class="tile"><div class="tile-value">41%</div><div class="tile-label">na mesma medida, com busca por palavra (BM25)</div></div>
<div class="tile neutro"><div class="tile-value">0,68 s</div><div class="tile-label">mediana da busca com reranker; 0,06 s sem ele</div></div>
</div>

<div class="toc-box" markdown="1">
**Neste post**

* TOC
{:toc}
</div>

## O que é RAG, e o que comparei

RAG (geração aumentada por recuperação) é buscar trechos dos seus documentos e entregá-los ao modelo junto com a pergunta [[1]](#ref-1). Se a busca não acha a nota certa, o modelo responde sem ela. Por isso medi a busca sozinha primeiro, sem gerar nenhuma resposta.

O estudo inteiro tem nove formas de dar contexto a um modelo. Este post cobre as cinco de busca; a [parte 2]({{ "/pt/2026/12/31/rag-modelo-local-ou-sonnet/" | relative_url }}) usa as outras e compara modelos locais com o Claude Sonnet.

| Sigla | Nome | O que o modelo recebe | Onde está |
|---|---|---|---|
| M0 | Sem contexto | só a pergunta | parte 2 |
| M1 | Notas inteiras | todas as notas que couberem | parte 2 |
| **M2** | **Busca por palavra** | trechos com as mesmas palavras da pergunta (BM25) | **aqui** |
| **M3** | **Busca por significado** | trechos com sentido parecido (vetores) | **aqui** |
| **M4** | **Busca híbrida** | M2 e M3 fundidas numa lista só (RRF) | **aqui** |
| **M5** | **Híbrida + reranker** | M4 reordenada por um modelo que lê pergunta e trecho juntos | **aqui** e parte 2 |
| **M6** | **M5 + links** | M5, incluindo notas ligadas às primeiras por wikilinks | **aqui** |
| M7 | Busca agêntica | nada; o próprio modelo lista, procura e lê as notas | parte 2 |
| M8 | Contexto ideal | exatamente as notas do gabarito; serve de teto | parte 2 |

<figure class="fig anim" tabindex="0">
<div class="anim-palco">
{% include diagramas/rag-busca-fluxo-pt.svg %}
</div>
<ol class="anim-passos">
<li>M2 procura trechos com as mesmas palavras da pergunta.</li>
<li>M3 procura trechos com sentido parecido.</li>
<li>M4 junta as duas listas numa só.</li>
<li>M5 relê cada trecho junto com a pergunta e reordena a lista.</li>
<li>M6 acrescenta notas ligadas às primeiras e reordena de novo.</li>
<li>Cada método entrega 10 trechos, um por nota.</li>
</ol>
<figcaption>Cada método acrescenta uma etapa ao anterior. A pergunta do estudo é se cada etapa paga o próprio custo.</figcaption>
</figure>

## Ambiente

| Item | Valor |
|---|---|
| Notas | 78 arquivos Markdown de um homelab, 156 mil tokens, cortados em 830 trechos |
| Corte | por seção, 1.000 caracteres com 150 de sobreposição |
| Perguntas | 90 no total; 73 têm nota de origem e entram aqui |
| Embeddings | Qwen3-Embedding-0.6B (Q8_0), 1.024 dimensões |
| Reranker | bge-reranker-v2-m3 (Q8_0) |
| Servidor | llama.cpp `7a7142b`, Vulkan, Radeon RX 7900 XTX de 24 GB |
| Busca | Python puro, sem banco vetorial; BM25 com k1 = 1,5 e b = 0,75 |

As 17 perguntas que ficaram de fora são 15 cuja resposta não existe nas notas e 2 de conhecimento geral. Não há nota certa para achar nelas.

**Três medidas aparecem no texto.** *Acerto em primeiro* (hit@1) é a parcela de perguntas em que a primeira nota da lista é uma das certas. *Recall@10* é quanto das notas certas aparece entre os 10 trechos entregues. *MRR* resume a posição da primeira nota certa: 1 se vem em primeiro, 0,5 se vem em segundo.

## O reranker melhorou o topo da lista

| Método | 1º lugar | MRR | Recall@10 | Latência mediana |
|---|---|---|---|---|
| Por palavra (M2) | 41% (30 a 53) | 0,56 | 74% (65 a 83) | 0,01 s |
| Por significado (M3) | 55% (44 a 66) | 0,68 | 82% (74 a 89) | 0,07 s |
| Híbrida (M4) | 52% (41 a 63) | 0,65 | 85% (78 a 91) | 0,06 s |
| Híbrida + reranker (M5) | 66% (53 a 77) | 0,76 | 89% (83 a 94) | 0,68 s |
| M5 + links (M6) | 66% (53 a 77) | 0,77 | 89% (83 a 94) | 1,60 s |

Entre parênteses, o intervalo de 95%. A latência inclui a rede entre o meu computador e o servidor.

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/fase1-pt.svg" | relative_url }}" alt="Acerto em primeiro lugar: M2 41%, M3 55%, M4 52%, M5 66%, M6 66%. Recall@10: M2 74%, M3 82%, M4 85%, M5 89%, M6 89%. Barras mostram intervalos de 95%, largos e sobrepostos.">
<figcaption>As barras são largas porque são 73 perguntas. Olhe a diferença entre métodos na figura seguinte, não a sobreposição das barras aqui.</figcaption>
</figure>

Como todos responderam às mesmas perguntas, comparo pergunta a pergunta. Quando o intervalo da diferença inclui zero, trato como **diferença não demonstrada**.

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/pares-pt.svg" | relative_url }}" alt="Diferenças pareadas em pontos. Em primeiro lugar: híbrida menos significado -3, reranker menos híbrida +14, reranker menos palavra +25, links menos reranker 0. Entre as 10: +3, +4, +15 e 0. Só reranker menos híbrida em primeiro lugar e reranker menos palavra excluem zero.">
<figcaption>Pontos cheios: o intervalo exclui zero. Pontos vazios: diferença não demonstrada.</figcaption>
</figure>

**O reranker superou a busca por palavra em tudo.** No recall@10, o ganho foi de 14,8 pontos (8,2 a 22,4). Em 16 perguntas ele trouxe mais notas certas, e em nenhuma trouxe menos.

**Sobre a híbrida, ele melhorou a ordem.** Foram 13,7 pontos a mais em primeiro lugar (1,4 a 26,0). No recall@10, os 4,1 pontos têm intervalo de −0,2 a 9,1: não dá para afirmar ganho.

**A híbrida não se separou da busca por significado.** Ela ficou 2,7 pontos abaixo em primeiro lugar e 3,3 acima no recall@10, com zero dentro dos dois intervalos. O artigo original do RRF relata ganho sobre os sistemas isolados [[2]](#ref-2), e o benchmark BEIR aponta o reranking entre os melhores em média, com custo computacional alto [[3]](#ref-3). Aqui, só a parte do reranker apareceu com clareza.

São várias comparações sem correção estatística. As que passam raspando do zero, como reranker contra significado no recall@10 (0,2 a 14,4), precisam de outra amostra antes de virar regra.

## Um trecho por nota foi o ganho mais barato

Com 10 trechos, é comum três ou quatro virem da mesma nota e ocuparem o lugar de outra. Entregar só o melhor trecho de cada nota subiu o recall@10 da híbrida em 7,8 pontos (3,9 a 12,3) e o do reranker em 6,8 (2,7 a 11,9).

O tamanho do contexto praticamente não mudou, e a regra cabe em duas linhas de código. Há uma troca: se a resposta ocupa vários trechos da mesma nota, você entrega só um. O recall mede a nota, não o trecho exato.

## Seguir links não ajudou

Minhas notas têm wikilinks, e a ideia era boa: se uma nota entra no topo, as ligadas a ela também podem servir. O resultado no recall@10 foi de −0,2 ponto (−4,1 a 3,4), com a mediana indo de 0,68 s para 1,60 s.

Isso vale para um passo de links numa base de 78 notas. Não testei grafos de conhecimento nem bases maiores.

## O que eu montaria

1. **Comece pela busca por significado com um trecho por nota.** Nesta amostra, ela não se separou da híbrida e tem menos peças.
2. **Junte palavra e significado se as suas perguntas têm códigos e nomes exatos.** É uma hipótese razoável, mas eu não a demonstrei.
3. **Acrescente o reranker quando a ordem importar**, por exemplo se você entrega poucos trechos. Ele custou cerca de 0,6 s por pergunta.
4. **Deixe os links para depois**, e só com medição nas suas notas.

Para o restante do estudo escolhi híbrida + reranker, um trecho por nota, 10 trechos.

## Como reproduzir

Você precisa de Python 3.12 ou mais novo e de dois servidores `llama-server`: um de embeddings e um de reranking. Os scripts estão em [`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo), com um exemplo de três notas.

```bash
# embeddings e reranker, cada um na sua porta
llama-server -m Qwen3-Embedding-0.6B-Q8_0.gguf --embeddings \
  -c 4096 -b 2048 -ub 2048 -ngl 99 -np 1 --cache-ram 0 --port 8084
llama-server -m bge-reranker-v2-m3-Q8_0.gguf --reranking \
  -c 2048 -b 2048 -ub 2048 -ngl 99 -np 1 --cache-ram 0 --port 8085

# suas notas em corpus/, suas perguntas em questions/avaliacao.jsonl
export RAG_ROOT=$PWD/exemplo EMBED_URL=http://127.0.0.1:8084 RERANK_URL=http://127.0.0.1:8085
python3 scripts/fase1.py avaliacao
```

**Critério de sucesso:** o script termina com uma tabela por método, também gravada em `results/fase1-avaliacao.md`. Para refazer as tabelas deste post a partir dos dados publicados, rode `python3 scripts/tabelas.py`.

O que mais dá trabalho não é código: é escrever perguntas e marcar a nota certa **antes** de ver qualquer resultado.

## O que deu errado

**Um lote de embeddings travou um servidor em uso.** Mandei cerca de 40 pedidos ao servidor que já atendia outros serviços. O `llama-server` guarda prompts em RAM com teto padrão de 8 GiB [[4]](#ref-4), e o processo chegou a 5,2 GB. A máquina ficou com 2 GB livres, outro modelo passou a reler o disco sem parar e o embedding ficou fora por cerca de 20 minutos. Para lotes, suba um servidor separado com `--cache-ram 0`.

**A varredura de segredos deu zero achados, e o texto ainda tinha dados pessoais.** Ela procurava chaves, IPs e e-mails. A leitura achou nome em rótulo de câmera, sobrenome em URL e identificadores de dispositivos. Uma segunda leitura, antes deste post, ainda achou números que desfaziam os pseudônimos. Varredura limpa não substitui leitura.

## Limites

**Desta parte:**

- **Corpus pequeno**, 78 notas de um só homelab. Em bases grandes, a distância entre os métodos pode ser outra.
- **O método foi escolhido com as mesmas perguntas da avaliação.** O número do M5 pode estar otimista.
- **Perguntas e gabarito foram escritos e revisados por agentes Claude Sonnet**, a partir das notas. Quem escreve lendo a nota tende a repetir as palavras dela.
- Um único modelo de embedding, um reranker e um tamanho de corte.

**Do estudo completo, que pesam na parte 2:**

- Poucos modelos, quase todos Qwen; o de 35B é de outra geração e é MoE (só parte dos pesos trabalha a cada token).
- As respostas são julgadas pelo próprio 35B local, que julga também as suas. **A conferência humana ainda não foi feita.** Uma segunda avaliação às cegas, por outro modelo (Claude Opus), concordou em 89% das notas de acerto e 88% das de invenção, em 201 respostas.
- Sonnet com 1 repetição, sem as notas inteiras (M1) e sem a busca agêntica (M7), acessado pelo opencode com assinatura: há linhas fixas no prompt, e a temperatura não é ajustável. Modelos locais com 3 repetições (M1 com 1).
- Nas notas inteiras (M1), o corte em cerca de 115 mil tokens deixou 23 das 78 notas de fora.
- A latência do Sonnet não é comparável com a local.

## Material

Em [`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo) estão os scripts, as métricas por pergunta, as versões e o código das figuras.

## Referências

1. <span id="ref-1"></span>Lewis et al., [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks](https://arxiv.org/abs/2005.11401), 2020. Define RAG como a combinação de um modelo gerador com uma memória externa consultada por busca.
2. <span id="ref-2"></span>Cormack, Clarke e Büttcher, [Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf), SIGIR 2009. Fórmula do RRF e o ganho relatado sobre os sistemas isolados.
3. <span id="ref-3"></span>Thakur et al., [BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models](https://arxiv.org/abs/2104.08663), 2021. BM25 como base robusta e reranking entre os melhores em média, com custo alto.
4. <span id="ref-4"></span>llama.cpp, [documentação do servidor](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md), consultada em 31/12/2026. Padrão de 8.192 MiB em `--cache-ram`.

---

**Mario Menezes** — infraestrutura, Kubernetes e service mesh. Comentários, dúvidas ou correções: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
