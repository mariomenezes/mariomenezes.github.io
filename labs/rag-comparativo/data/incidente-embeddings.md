# Incidente: lote de embeddings no servidor em uso (2026-12-30)

- Cerca de 40 pedidos de 16 textos ao servidor de embeddings que já atendia outros serviços.
- O `llama-server` guarda prompts em RAM, com teto padrão de 8 GiB (`--cache-ram 8192`). O processo chegou a 5,2 GB.
- Sobraram 2 GB livres; outro modelo, lido por mmap, passou a reler o disco a cerca de 800 MB/s. O embedding parou por cerca de 20 min.
- Reiniciar o servidor de embeddings resolveu na hora.
- Correção no experimento: servidores próprios para o lote, com `--cache-ram 0`, e lotes de 8 textos.
