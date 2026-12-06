# Diagramas Mermaid exportados

Os diagramas do post são renderizados no navegador pelo layout. Para reusar fora do blog
(LinkedIn, slides), exporte com o mermaid-cli, sem instalar nada no host:

```sh
docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v "$PWD":/data minlag/mermaid-cli:latest \
  -i /data/rodada-pt.mmd -o /data/rodada-pt.png -c /data/config.json -b white -s 2
```

`-s 2` dobra a resolução. Troque `.png` por `.svg` para a versão vetorial.
`config.json` traz a paleta do blog (azul de referência, laranja de foco).
