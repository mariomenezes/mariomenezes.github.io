// Player de diagramas em passos. O SVG marca o que aparece em cada passo:
//   data-from="2"  visível a partir do passo 2
//   data-on="2 3"  em destaque nos passos 2 e 3
// Sem JavaScript o diagrama aparece completo, com a lista de passos.
(function () {
  "use strict";
  var reduzido = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function montar(fig) {
    var passos = [].slice.call(fig.querySelectorAll(".anim-passos li"));
    var svg = fig.querySelector("svg");
    var n = passos.length;
    if (!svg || !n) return;
    var en = document.documentElement.lang === "en";
    var T = en ? { play: "Play", pause: "Pause", prev: "Previous step", next: "Next step", go: "Go to step " }
               : { play: "Tocar", pause: "Pausar", prev: "Passo anterior", next: "Próximo passo", go: "Ir para o passo " };
    var DUR = 4200, atual = 1, t = 0, ultimo = null, tocando = !reduzido, visivel = false, quadro = null;

    var barra = document.createElement("div");
    barra.className = "anim-barra";
    function botao(txt, rotulo, fn) {
      var b = document.createElement("button");
      b.type = "button"; b.textContent = txt; b.setAttribute("aria-label", rotulo);
      b.addEventListener("click", fn);
      return b;
    }
    var bPrev = botao("‹", T.prev, function () { manual(atual - 1); });
    var bPlay = botao("", "", function () { tocando = !tocando; rodar(); });
    var bNext = botao("›", T.next, function () { manual(atual + 1); });
    var trilho = document.createElement("div");
    trilho.className = "anim-trilho";
    var cheios = passos.map(function (_, i) {
      var seg = botao("", T.go + (i + 1), function () { manual(i + 1); });
      var c = document.createElement("span");
      seg.appendChild(c); trilho.appendChild(seg);
      return c;
    });
    barra.append(bPrev, bPlay, bNext, trilho);
    fig.querySelector(".anim-palco").after(barra);

    function ir(p) {
      atual = ((p - 1 + n) % n) + 1; t = 0;
      svg.querySelectorAll("[data-from]").forEach(function (el) {
        el.classList.toggle("oculto", atual < +el.dataset.from);
      });
      svg.querySelectorAll("[data-on]").forEach(function (el) {
        el.classList.toggle("ativo", el.dataset.on.split(" ").indexOf(String(atual)) >= 0);
      });
      passos.forEach(function (li, i) { li.classList.toggle("ativo", i + 1 === atual); });
      seguir();
      pintar();
    }
    // Em tela estreita o diagrama rola: leva o destaque do passo para o centro.
    function seguir() {
      var palco = fig.querySelector(".anim-palco"), alvos = svg.querySelectorAll(".cx.ativo, g.node.ativo, .messageText.ativo");
      if (palco.scrollWidth <= palco.clientWidth || !alvos.length) return;
      var caixas = [].map.call(alvos, function (e) { return e.getBoundingClientRect(); });
      var esq = Math.min.apply(null, caixas.map(function (r) { return r.left; }));
      var dir = Math.max.apply(null, caixas.map(function (r) { return r.right; }));
      var c = palco.getBoundingClientRect();
      // cabe na tela: centraliza o conjunto; não cabe: começa pelo primeiro destaque
      var delta = dir - esq <= c.width ? (esq + dir) / 2 - (c.left + c.width / 2) : esq - c.left - 12;
      palco.scrollBy({ left: delta, behavior: reduzido ? "auto" : "smooth" });
    }
    function pintar() {
      cheios.forEach(function (c, i) {
        var v = i + 1 < atual ? 1 : i + 1 > atual ? 0 : tocando ? t / DUR : 1;
        c.style.transform = "scaleX(" + v + ")";
      });
    }
    function manual(p) { tocando = false; ir(p); rodar(); }
    function laco(agora) {
      if (ultimo !== null) t += agora - ultimo;
      ultimo = agora;
      if (t >= DUR) ir(atual + 1); else pintar();
      quadro = requestAnimationFrame(laco);
    }
    function rodar() {
      cancelAnimationFrame(quadro); ultimo = null;
      bPlay.textContent = tocando ? "❚❚" : "▶";
      bPlay.setAttribute("aria-label", tocando ? T.pause : T.play);
      fig.classList.toggle("pausado", !(tocando && visivel));
      if (tocando && visivel) quadro = requestAnimationFrame(laco);
      pintar();
    }

    svg.addEventListener("click", function () { tocando = !tocando; rodar(); });
    fig.addEventListener("keydown", function (e) {
      if (e.key === "ArrowLeft") manual(atual - 1);
      else if (e.key === "ArrowRight") manual(atual + 1);
      else return;
      e.preventDefault();
    });
    fig.classList.add("pronto");
    ir(1);
    new IntersectionObserver(function (es) {
      visivel = es[0].isIntersecting; rodar();
    }, { threshold: 0.35 }).observe(fig);
  }

  window.montarDiagrama = montar;
  document.querySelectorAll("figure.anim").forEach(montar);
})();
