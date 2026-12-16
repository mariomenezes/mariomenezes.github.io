// Transforma um diagrama Mermaid já desenhado em diagrama em passos.
// Depois do <pre class="mermaid"> vem uma <ol class="anim-passos">, e cada <li> diz
// o que destacar: data-nos="A B" (nós do fluxograma) ou data-msgs="1 2" (mensagens
// de um diagrama de sequência, na ordem em que aparecem).
function marcar(el, passos, desde) {
  if (!el || !passos.length) return;
  el.dataset.on = passos.join(" ");
  if (desde > 1) el.dataset.from = desde;
}

export function ligarMermaid() {
  document.querySelectorAll("pre.mermaid").forEach(function (pre) {
    const lista = pre.nextElementSibling, svg = pre.querySelector("svg");
    if (!svg || !lista || !lista.classList.contains("anim-passos")) return;
    const onde = {};
    [...lista.children].forEach(function (li, i) {
      (li.dataset.nos || li.dataset.msgs || "").split(" ").forEach(function (k) {
        if (k) (onde[k] = onde[k] || []).push(i + 1);
      });
    });
    const primeiro = k => (onde[k] || [1])[0];
    const usados = new Set();

    svg.querySelectorAll("g.node, g.cluster").forEach(function (g) {
      const k = Object.keys(onde).find(k => new RegExp("(^|-)flowchart-" + k + "-\\d+$").test(g.id) || g.id === k || g.id.endsWith("-" + k));
      if (!k) return;
      usados.add(k);
      if (g.classList.contains("node")) marcar(g, onde[k], primeiro(k));
    });
    svg.querySelectorAll("path.flowchart-link").forEach(function (p) {
      const id = p.getAttribute("data-id") || p.id;
      const m = id.match(/L[_-]([A-Za-z0-9]+)[_-]([A-Za-z0-9]+)[_-]\d+$/);
      if (!m || !onde[m[2]]) return;
      const desde = Math.max(primeiro(m[1]), primeiro(m[2]));
      marcar(p, onde[m[2]], desde);
      const rotulo = svg.querySelector('.edgeLabel [data-id="' + id + '"]');
      if (rotulo && desde > 1) rotulo.closest(".edgeLabel").dataset.from = desde;
    });

    const textos = svg.querySelectorAll(".messageText");
    const linhas = svg.querySelectorAll('[class^="messageLine"]');
    textos.forEach(function (t, i) {
      const k = String(i + 1);
      if (!onde[k]) return;
      usados.add(k);
      marcar(t, onde[k], primeiro(k));
      marcar(linhas[i], onde[k], primeiro(k));
    });

    const faltam = Object.keys(onde).filter(k => !usados.has(k));
    if (faltam.length) console.warn("diagrama: itens não encontrados " + faltam.join(" "));

    const fig = document.createElement("figure");
    fig.className = "anim mm";
    fig.tabIndex = 0;
    const palco = document.createElement("div");
    palco.className = "anim-palco";
    pre.before(fig);
    palco.appendChild(pre);
    // Diagrama largo: não encolhe abaixo de 65% do tamanho natural; rola e segue o passo.
    const largura = svg.viewBox.baseVal && svg.viewBox.baseVal.width;
    if (largura) svg.style.minWidth = Math.max(560, Math.round(largura * 0.65)) + "px";
    fig.append(palco, lista);
    window.montarDiagrama(fig);
  });
}
