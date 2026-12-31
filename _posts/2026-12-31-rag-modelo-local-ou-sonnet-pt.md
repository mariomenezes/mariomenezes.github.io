---
title: "Um modelo de 4B com busca acertou mais que o Sonnet sem contexto, mas nenhum modelo local substituiu o Sonnet"
lang: pt-BR
permalink: /pt/2026/12/31/rag-modelo-local-ou-sonnet/
description: "Qwen de 4B, 9B e 35B contra o Claude Sonnet em 90 perguntas sobre notas de um homelab: o que pesou mais, tamanho ou contexto, quanto cada um inventa e onde o modelo local chega perto."
resumo: "4B, 9B e 35B locais contra o Claude Sonnet, com e sem contexto. Nos fatos, contexto pesou mais que tamanho. O 35B chegou perto no acerto e inventou mais."
image: /assets/img/rag-comparativo/capa-post2-pt.png
---

*[Read in English]({{ "/en/2026/12/31/rag-modelo-local-ou-sonnet/" | relative_url }})*

<p class="status"><span class="pill">Laboratório</span> <span>Parte 2 de 2 · medições de 30 e 31 de dezembro de 2026 · números preliminares, ver <a href="#limites">limites</a></span></p>

<p class="lead">Dá para trocar o Claude Sonnet por um modelo que roda em casa, se ele puder consultar as suas notas? Pelo critério que fixei antes de medir, não. O melhor modelo local chegou a 4 pontos do Sonnet no acerto, mas inventou em 19% das respostas, contra 9%.</p>

<div class="callout">
<p><strong>Por que os números são preliminares.</strong> Quem deu as notas foi um modelo local, e a minha conferência manual ainda não foi feita. Uma segunda avaliação às cegas, por outro modelo, concordou em 89% das notas de acerto e 88% das de invenção. Isso não substitui a conferência humana.</p>
</div>

<div class="key" markdown="1">
**Em resumo**

- **Nos fatos das notas, contexto pesou mais que tamanho.** O 4B com busca acertou 69% das perguntas de um fato só; o Sonnet sem contexto, 5%.
- **Em raciocínio, tamanho pesou mais.** O 4B com busca fez 32%; o Sonnet sem contexto, 57%.
- **Nenhum modelo local passou no critério de substituição**, em nenhuma das cinco categorias.
- **Com as notas certas na mão, o 35B quase empatou com o Sonnet:** 97% contra 99%. O que mais o separa do teto é a busca.
- **Com a busca, a invenção também aumentou**, nos quatro modelos.
</div>

<div class="tiles">
<div class="tile"><div class="tile-value">50%</div><div class="tile-label">de acerto do 4B com busca, em 90 perguntas; o Sonnet sem contexto fez 31%</div></div>
<div class="tile foco"><div class="tile-value">40%</div><div class="tile-label">das respostas do 4B com busca têm invenção; o Sonnet sem contexto, 0%</div></div>
<div class="tile"><div class="tile-value">77% e 82%</div><div class="tile-label">de acerto com a mesma busca: 35B local e Sonnet</div></div>
</div>

<div class="toc-box" markdown="1">
**Neste post**

* TOC
{:toc}
</div>

## O que comparei

RAG é buscar trechos dos seus documentos e entregá-los ao modelo com a pergunta. Na [parte 1]({{ "/pt/2026/12/31/rag-qual-busca-recupera-melhor/" | relative_url }}) medi cinco buscas e escolhi uma. Aqui, quatro modelos respondem com quantidades diferentes de ajuda.

| Sigla | Nome | O que o modelo recebe | Onde está |
|---|---|---|---|
| **M0** | **Sem contexto** | só a pergunta | **aqui** |
| **M1** | **Notas inteiras** | todas as notas que couberam em ~115 mil tokens | **aqui**, só locais |
| M2 a M4 | Buscas por palavra, por significado e híbrida | 10 trechos | parte 1 |
| **M5** | **Busca** (híbrida + reranker) | 10 trechos, um por nota | **aqui** |
| M6 | M5 + links | 10 trechos, incluindo notas ligadas | parte 1 |
| **M7** | **Busca agêntica** | nada; o modelo lista, procura e lê as notas, em até 10 chamadas | **aqui**, só locais |
| **M8** | **Contexto ideal** | exatamente as notas do gabarito; é o teto | **aqui** |

São 90 perguntas: 20 de fato em uma nota, 20 que exigem várias notas, 15 sobre algo que mudou com o tempo, 15 cuja resposta não existe nas notas e 20 gerais ou de raciocínio.

Cada resposta recebe duas notas. **Acerto** vai de 0 a 100% conforme os fatos obrigatórios presentes. **Invenção** marca a resposta que afirma algo contrário às notas, ou que responde quando deveria dizer "não sei".

## Ambiente

| Item | Valor |
|---|---|
| Qwen3.5-4B e Qwen3.5-9B | IQ4_XS, 2,48 GB e 5,17 GB |
| Qwen4-35B-A3B | UD-IQ4_XS, MoE (só parte dos pesos trabalha a cada token) |
| Claude Sonnet 5.6 | pelo opencode, com assinatura, sem ferramentas |
| Servidor local | llama.cpp `7a7142b`, Vulkan, Radeon RX 7900 XTX de 24 GB |
| Raciocínio (thinking) | desligado nos locais |
| Amostragem local | temperatura 1,0, top-p 0,95, top-k 20 |
| Volume | 3.780 respostas, nenhuma chamada com erro |
| Juiz | o próprio 35B, sem saber qual modelo ou método respondeu |

## O retrato geral

| Acerto (%) | 4B | 9B | 35B | Sonnet |
|---|---|---|---|---|
| Sem contexto (M0) | 17 | 19 | 27 | 31 |
| Busca (M5) | 50 | 56 | 77 | 82 |
| Notas inteiras (M1) | 46 | 56 | 85 | não medido |
| Busca agêntica (M7) | 26 | 39 | 88 | não medido |
| Contexto ideal (M8) | 66 | 73 | 97 | 99 |

| Invenção (%) | 4B | 9B | 35B | Sonnet |
|---|---|---|---|---|
| Sem contexto (M0) | 17 | 16 | 4 | 0 |
| Busca (M5) | 40 | 30 | 19 | 9 |
| Notas inteiras (M1) | 53 | 20 | 10 | não medido |
| Busca agêntica (M7) | 28 | 39 | 7 | não medido |
| Contexto ideal (M8) | 21 | 17 | 1 | 0 |

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/acerto-invencao-pt.svg" | relative_url }}" alt="Dispersão de acerto por invenção para quatro modelos e cinco métodos. O 4B e o 9B ficam no meio, com invenção de 16% a 53%. O 35B com busca agêntica fica em 88% de acerto e 7% de invenção, e com contexto ideal em 97% e 1%, perto do Sonnet, em 99% e 0%.">
<figcaption>O melhor lugar é embaixo e à direita. Os modelos de 4B e 9B não chegam lá nem com o contexto ideal.</figcaption>
</figure>

O acerto de 17% do 4B sem contexto quase todo vem das perguntas sem resposta, em que dizer "não sei" conta como certo. Fora delas, ele acerta 2%.

## Tamanho ou contexto?

**No conjunto, contexto pesou mais.** Dar a busca ao mesmo modelo rendeu de 33 a 51 pontos de acerto. Trocar o 4B pelo 9B, com a mesma busca, rendeu 6. Trocar o 9B pelo 35B rendeu 22.

| O que mudou | Efeito no acerto (pontos) |
|---|---|
| 4B ganha busca | +32,8 (24,3 a 41,5) |
| 9B ganha busca | +36,1 (28,1 a 43,9) |
| 35B ganha busca | +50,0 (41,3 a 58,7) |
| Sonnet ganha busca | +51,1 (41,7 a 60,6) |
| De 4B para 9B, com busca | +5,7 (0,9 a 10,7) |
| De 9B para 35B, com busca | +21,7 (16,7 a 26,9) |

O 4B com busca ficou 19,3 pontos acima do Sonnet sem contexto (8,7 a 30,0). Faz sentido: nenhum modelo tem como saber o que está nas minhas notas. O preço foi a invenção, 39,6 pontos maior (31,5 a 47,8).

**Os dois efeitos se somam, e o modelo maior aproveita melhor o contexto.** O ganho do 35B com a busca foi 17,2 pontos maior que o do 4B (10,4 a 23,7).

<figure class="fig">
<img src="{{ "/assets/img/rag-comparativo/contexto-tamanho-pt.svg" | relative_url }}" alt="Dois painéis de acerto por modelo. Em fato de uma nota, a linha com busca vai de 69% no 4B a 78% no Sonnet, e a linha sem contexto fica entre 0% e 5%. Em geral ou raciocínio, com busca vai de 32% a 92%, e sem contexto de 7% a 57%.">
<figcaption>À esquerda, as linhas são quase planas e distantes: o contexto decide. À direita, elas sobem: o tamanho também conta. As faixas são intervalos de 95%.</figcaption>
</figure>

**Em perguntas gerais ou de raciocínio, a conclusão se inverte para o 4B.** Com busca, ele ficou 25 pontos abaixo do Sonnet sem contexto (intervalo de 1,7 a 49,2). O 9B com busca ficou 3,3 abaixo, com intervalo que inclui zero.

## Quando o local substitui o Sonnet

Fixei a regra antes de rodar. Com a mesma busca, o local substitui o Sonnet numa categoria se ficar **no máximo 5 pontos abaixo no acerto e não inventar mais**. Nenhum passou.

| 35B menos Sonnet, com busca | Acerto (pontos) | Invenção (pontos) |
|---|---|---|
| Todas | −4,4 (−8,7 a −0,4) | +9,6 (2,6 a 17,4) |
| Fato em uma nota | +2,5 (0,0 a 7,5) | +11,7 (0,0 a 25,0) |
| Várias notas | −3,3 (−15,8 a 9,2) | +23,3 (1,7 a 43,3) |
| Mudou no tempo | −14,4 (−24,4 a −5,6) | +4,4 (−20,0 a 31,1) |
| Sem resposta | −2,2 (−6,7 a 0,0) | +2,2 (0,0 a 6,7) |
| Geral ou raciocínio | −6,7 (−18,3 a 0,0) | +3,3 (0,0 a 8,3) |

O critério é duro: com 15 ou 20 perguntas por categoria, uma invenção a mais reprova. Mesmo assim, ele separa bem os casos:

- **4B e 9B:** longe do Sonnet, 32 e 26 pontos abaixo no acerto geral. Um 4B que inventa em 40% das respostas não serve para responder sem revisão.
- **35B em fatos, várias notas e perguntas sem resposta:** acerto médio dentro da margem de 5 pontos. O que reprova é a invenção. Pode servir se a resposta mostrar a nota de origem e alguém conferir.
- **35B no que mudou com o tempo:** 14 pontos abaixo, o pior caso. Até o Sonnet inventou em 33% dessas respostas. A busca parece ser a causa: com as notas inteiras, o 35B fez 93% nessa categoria, sem inventar. Dez trechos podem trazer só parte da história.

## Onde o 35B perde: na busca

Com as notas certas na mão, o 35B fez 97% e o Sonnet 99%. A diferença, de −2,4 pontos, tem intervalo de −5,4 a 0,0. Da busca ao contexto ideal, o 35B ganha 20 pontos e o Sonnet, 18. Para esses dois modelos, melhorar a busca rende mais que trocar de modelo.

**A busca agêntica foi o melhor caminho do 35B.** Procurando e lendo as notas sozinho, ele acertou 10,7 pontos a mais que com a busca pronta (3,5 a 18,1) e inventou 11,5 a menos (4,4 a 18,9). O custo é tempo: mediana de 16,2 s por resposta, contra 4,5 s.

Seus 88% são mais que os 82% do Sonnet com busca, mas o intervalo da diferença inclui zero, e o Sonnet não foi medido com busca agêntica. **Não é uma vitória do modelo local; é a próxima medição a fazer.**

**Nos modelos pequenos, ela piorou o acerto.** O 4B perdeu 24,3 pontos e o 9B, 16,5. Aqui, eles se saíram melhor recebendo os trechos prontos.

**As notas inteiras não compensaram o custo.** São 115 mil tokens por pergunta e cerca de 80 s por resposta no 35B. O ganho de 7,8 pontos sobre a busca não ficou demonstrado (−2,0 a 17,6). Nas perguntas cujas notas couberam inteiras, porém, ele chegou a 98%.

## O que eu faria

1. **Dê contexto antes de trocar de modelo.** Foi o maior ganho médio nos quatro modelos.
2. **Para fatos, com fonte à vista, um 35B local é viável.** Exija a citação da nota.
3. **Para respostas sem revisão, fique com o modelo maior**, ou limite o local a dizer onde está a informação.
4. **Com um modelo capaz, teste a busca agêntica.** Com um pequeno, entregue os trechos prontos.
5. **Date as notas e marque o que foi substituído.** Com a busca, as perguntas sobre mudanças foram as que mais geraram invenção. É uma sugestão; não testei o efeito.

## Como reproduzir

Os scripts estão em [`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo). Depois da fase 1 da parte 1, com um `llama-server` do modelo a testar na porta 8099:

```bash
llama-server -m Qwen3.5-9B-IQ4_XS.gguf -ngl 99 -c 131072 -np 1 -fa on \
  -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --jinja --cache-ram 0 --port 8099

export LLM_URL=http://127.0.0.1:8099
python3 scripts/run.py --set avaliacao --models 9b \
  --methods m0,best,m1,m7,m8 --reps 3 --out fase2-9b
python3 scripts/judge.py      # com o modelo juiz na mesma porta
python3 scripts/tabelas.py
```

**Critério de sucesso:** `run.py` imprime uma linha por resposta, sem erro, e `tabelas.py` mostra acerto e invenção por método. O nome em `--models` é só um rótulo; quem responde é o modelo carregado no servidor.

## O que deu errado

**O 4B não usava as ferramentas.** No piloto da busca agêntica, ele respondeu sem consultar nada em 8 de 10 perguntas. Mudei a instrução para exigir consulta antes de dizer "não sei", para os quatro modelos, e caiu para 2 de 10. Na medição final, ainda foram 34 de 270.

**Um erro 429 que não era limite de uso.** Sem o plugin de login de terceiros, o opencode com assinatura devolvia `429 rate_limit_error`. Parecia cota esgotada; era autenticação. Antes de esperar a cota voltar, teste a credencial.

**"Não sei" não serve para medir invenção.** Contar respostas que começam com "não sei" superestimou o problema, porque alguns modelos dizem isso e depois respondem. Foi preciso julgar o texto inteiro.

## Quanto confiar no juiz

Modelos que avaliam a si mesmos podem se favorecer [[1]](#ref-1), e juízes automáticos têm vieses conhecidos, como preferir respostas longas [[2]](#ref-2). Por isso separei 201 respostas para uma segunda avaliação. Por enquanto, quem a fez foi o Claude Opus, com a mesma rubrica e sem ver modelo, método nem a nota do juiz.

| Concordância exata (%) | Respostas | Acerto | Invenção |
|---|---|---|---|
| Todas | 201 | 89,1 (84,2 a 93,7) | 87,6 (83,3 a 91,8) |
| 4B | 51 | 84,3 | 74,5 |
| 9B | 49 | 81,6 | 81,6 |
| 35B | 63 | 95,2 | 95,2 |
| Sonnet | 38 | 94,7 | 100,0 |

O total passa dos 85% que eu tinha fixado, mas **a invenção dos modelos pequenos é o número menos firme do post**. Descontado o acaso, a concordância na invenção é só moderada (kappa de 0,58). Não apareceu favorecimento do 35B a si mesmo: a diferença média entre as avaliações dele foi de 0,0 ponto no acerto (−4,3 a 3,5).

O Opus é da mesma empresa que o Sonnet, então também pode ter viés.

## Limites

- **Corpus pequeno**, 78 notas de um só homelab.
- **Poucos modelos, quase todos Qwen.** O 35B é de outra geração e é MoE: a diferença para o 4B e o 9B não é só de tamanho.
- **Perguntas e gabarito foram escritos e revisados por agentes Claude Sonnet**, o que pode favorecer o Sonnet.
- **O juiz é o 35B local**, que julga também as próprias respostas. A concordância acima é com outro modelo; a amostra humana está pendente.
- **A busca (M5) foi escolhida com as mesmas perguntas da avaliação.**
- **Sonnet com 1 repetição**, sem notas inteiras (M1) nem busca agêntica (M7). O opencode com assinatura acrescenta linhas fixas ao prompt e não deixa ajustar a temperatura. Os locais têm 3 repetições (M1 com 1).
- **Nas notas inteiras, o corte em cerca de 115 mil tokens deixou 23 das 78 notas de fora**, e 22 das 73 perguntas com nota de origem perderam ao menos uma.
- **A latência do Sonnet não é comparável com a local**, por isso não a mostro.

## Material

Em [`labs/rag-comparativo`](https://github.com/mariomenezes/mariomenezes.github.io/tree/main/labs/rag-comparativo) estão os scripts, as notas de cada uma das 3.780 respostas, as versões e o código das figuras.

## Referências

1. <span id="ref-1"></span>Panickssery, Bowman e Feng, [LLM Evaluators Recognize and Favor Their Own Generations](https://arxiv.org/abs/2404.13076), 2024. Relação entre um modelo reconhecer o próprio texto e lhe dar nota maior.
2. <span id="ref-2"></span>Zheng et al., [Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena](https://arxiv.org/abs/2306.05685), 2023. Vieses de posição, de tamanho e de autofavorecimento em juízes automáticos.

---

**Mario Menezes** — infraestrutura, Kubernetes e service mesh. Comentários, dúvidas ou correções: [LinkedIn](https://www.linkedin.com/in/mario-a-menezes-costa/).
