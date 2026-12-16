"""Escreve a lista de passos depois de cada <pre class="mermaid"> dos posts.

Uso, na raiz do repositório:  python3 labs/diagramas/passos_mermaid.py
Cada passo é (nós ou mensagens, legenda em pt, legenda em en).
"""
import re
from html import escape

P = {
 '2026-10-28-gray-failure-canary-istio': [[
  ('G S', 'O gerador envia o tráfego com o header de feature, e o sidecar Envoy rotula cada requisição.', 'The generator sends traffic with the feature header, and the Envoy sidecar labels each request.'),
  ('V1 V2', 'O tráfego se divide ao meio entre a v1 e a v2.', 'Traffic splits in half between v1 and v2.'),
  ('P', 'As métricas vão para o Prometheus, só com as features permitidas.', 'Metrics go to Prometheus, only for allow-listed features.'),
  ('D E', 'O detector compara v2 e v1 da mesma feature e só registra o evento, em modo sombra.', 'The detector compares v2 and v1 of the same feature and only records the event, in shadow mode.')]],
 '2026-10-29-rag-homelab-visibilidade': [[
  ('V R', 'O Syncthing leva o vault do PC para uma réplica receive-only.', 'Syncthing copies the vault from the PC to a receive-only replica.'),
  ('I E Q', 'O indexador lê a réplica, gera os embeddings e grava no Qdrant.', 'The indexer reads the replica, creates embeddings and writes them to Qdrant.'),
  ('O M', 'Na consulta, o OpenCode chama a ferramenta MCP buscar_vault.', 'At query time, OpenCode calls the buscar_vault MCP tool.'),
  ('E Q L', 'Ela gera o embedding da pergunta, busca no Qdrant e registra a consulta.', 'It embeds the question, searches Qdrant and logs the query.')]],
 '2026-10-29-roteador-semantico-fallback': [[
  ('C R', 'O OpenCode fala com o roteador.', 'OpenCode talks to the router.'),
  ('X', 'A prioridade 1 é o modelo principal.', 'Priority 1 is the main model.'),
  ('F', 'Se ele falhar, entra o fallback de 14B.', 'If it fails, the 14B fallback takes over.')]],
 '2026-10-29-syncthing-vault': [[
  ('P H', 'O PC de trabalho e o hub trocam arquivos nos dois sentidos.', 'The work PC and the hub sync files both ways.'),
  ('R', 'O hub só envia para a réplica receive-only, usada pelo RAG.', 'The hub only sends to the receive-only replica used by the RAG.'),
  ('M', 'Os outros dispositivos ainda estão pendentes.', 'The other devices are still pending.')]],
 '2026-10-30-calibrar-sinais-roteamento': [[
  ('P K V', 'O pedido passa por duas leituras: padrões de segredo e o classificador Vela.', 'The request is read two ways: secret patterns and the Vela classifier.'),
  ('R', 'As regras são aplicadas por prioridade.', 'Rules are applied by priority.'),
  ('B', 'P(attack) a partir de 0,7: bloqueia.', 'P(attack) of 0.7 or more: blocked.'),
  ('L', 'Segredo detectado: só modelos locais.', 'Secret detected: local models only.'),
  ('D', 'P(deep) a partir de 0,85: modelo principal com raciocínio.', 'P(deep) of 0.85 or more: main model with reasoning.'),
  ('N', 'Nenhuma regra: modelo principal sem raciocínio.', 'No rule: main model without reasoning.')]],
 '2026-11-08-istio-multicluster-endpoint-fantasma': [[
  ('C E I', 'O istiod entrega ao Envoy do cliente os endpoints dos dois clusters.', 'istiod hands the client Envoy the endpoints from both clusters.'),
  ('A', 'Endpoint 1, o pod local: resposta em 2 ms.', 'Endpoint 1, the local pod: reply in 2 ms.'),
  ('X', 'Endpoint 2: um IP do cluster B que não existe no cluster A.', 'Endpoint 2: a cluster B IP that does not exist in cluster A.'),
  ('E', 'A conexão fica pendurada até o timeout de 10 s.', 'The connection hangs until the 10 s timeout.')]],
 '2026-11-08-simulador-decisao-nivel': [[
  ('R H', 'Requisições simuladas entram num histograma com os buckets do Istio.', 'Simulated requests go into a histogram with Istio buckets.'),
  ('W', 'Os dados viram janelas de 60 s por versão e feature.', 'Data becomes 60 s windows per version and feature.'),
  ('D', 'As regras reais do detector rodam sobre essas janelas.', 'The real detector rules run over those windows.'),
  ('S', 'A regra é escolhida só com a semente de calibração.', 'The rule is picked using only the calibration seed.'),
  ('A', 'A avaliação usa outra semente.', 'Evaluation uses a different seed.')]],
 '2026-12-05-kagent-instalacao-argocd': [[
  ('GIT A', 'O ArgoCD lê o repositório Git.', 'ArgoCD reads the Git repository.'),
  ('CRD', 'Primeiro entram as CRDs.', 'The CRDs go in first.'),
  ('SUB', 'Depois, o Substrate.', 'Then Substrate.'),
  ('K AG', 'Só então o kagent, com os agents e os schedules.', 'Only then kagent, with agents and schedules.'),
  ('M', 'Os agents acessam ferramentas por MCP.', 'Agents reach tools over MCP.'),
  ('SH G1 G2', 'O modelo é chamado por um shim, com failover para as GPUs de 16 GB.', 'The model is called through a shim, with failover to the 16 GB GPUs.')]],
 '2026-12-05-kagent-kubernetes-self-hosted': [[
  ('A H ST', 'Cada Agent aponta para um Harness, que define o sandbox.', 'Each Agent points to a Harness, which defines the sandbox.'),
  ('MC MPC R', 'O ModelConfig leva ao roteador de modelos, externo ao cluster.', 'The ModelConfig leads to the model router, outside the cluster.'),
  ('MCP S', 'Os RemoteMCPServer dão acesso às ferramentas.', 'RemoteMCPServers give access to tools.'),
  ('EP', 'A EgressPolicy autoriza a saída.', 'The EgressPolicy authorizes egress.')
 ], [
  ('S C E H1', 'Acionamento: schedule, CronJob, alerta ou um humano.', 'Trigger: schedule, CronJob, alert or a human.'),
  ('TR EX AU DG', 'Os agents, declarados em Git, fazem triagem, execução, auditoria e diagnóstico.', 'Agents declared in Git handle triage, execution, audit and diagnosis.'),
  ('MT MG MO MR MK MS', 'As ferramentas são servidores MCP.', 'Tools are MCP servers.'),
  ('RO L1 L2 PU', 'O roteador escolhe o modelo por regra de prioridade.', 'The router picks the model by priority rules.'),
  ('PR ES EV', 'O efeito é um pull request, um novo estado ou um comentário com evidência.', 'The effect is a pull request, a new state or a comment with evidence.'),
  ('H2 GA', 'Um humano faz o merge, e só então o GitOps aplica no cluster.', 'A human merges, and only then does GitOps apply it to the cluster.')
 ], [
  ('1', 'O gatilho dispara a execução.', 'The trigger starts the run.'),
  ('2', 'O controller cria a sessão no harness.', 'The controller creates the session in the harness.'),
  ('3 4', 'O modelo recebe as ferramentas e pede uma chamada.', 'The model gets the tools and asks for a call.'),
  ('5 6', 'O harness chama o servidor MCP.', 'The harness calls the MCP server.'),
  ('7 8', 'O resultado volta ao modelo, que responde.', 'The result goes back to the model, which answers.'),
  ('9', 'Transcrição, estado e custo voltam ao controller.', 'Transcript, state and cost go back to the controller.')]],
}

for post, diagramas in P.items():
    for lang, code in enumerate(('pt', 'en')):
        path = f'_posts/{post}-{code}.md'
        s = open(path).read()
        blocos = list(re.finditer(r'<pre class="mermaid">.*?</pre>\n(?:<ol class="anim-passos">.*?</ol>\n)?', s, re.S))
        assert len(blocos) == len(diagramas), (path, len(blocos))
        for m, passos in reversed(list(zip(blocos, diagramas))):
            pre = m[0].split('</pre>')[0] + '</pre>\n'
            attr = 'data-msgs' if passos[0][0][0].isdigit() else 'data-nos'
            ol = ''.join(f'<li {attr}="{p[0]}">{escape(p[1 + lang])}</li>\n' for p in passos)
            s = s[:m.start()] + pre + f'<ol class="anim-passos">\n{ol}</ol>\n' + s[m.end():]
        open(path, 'w').write(s)
print('ok')
