// Busca no cliente sobre /busca.json (gerado pelo Jekyll). Abre com Ctrl+K, ⌘K ou "/".
(function () {
  "use strict";
  var dlg = document.getElementById("busca");
  if (!dlg) return;
  var campo = dlg.querySelector("input"), lista = dlg.querySelector("ol"), aviso = dlg.querySelector(".busca-aviso");
  var idioma = document.documentElement.lang === "en" ? "en" : "pt-BR";
  var posts = null, sel = 0;

  function norm(s) { return s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
  function abrir() {
    if (!dlg.open) dlg.showModal();
    campo.focus(); campo.select();
    if (posts) return;
    fetch(dlg.dataset.indice).then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (d) {
        posts = d.filter(function (p) { return p.lang === idioma; }).map(function (p) {
          p.nt = norm(p.titulo); p.nc = norm(p.texto); return p;
        });
        buscar();
      })
      .catch(function () { aviso.textContent = idioma === "en" ? "Search index unavailable." : "Índice de busca indisponível."; });
  }
  function trecho(p, termo) {
    var i = p.nc.indexOf(termo);
    if (i < 0) return p.resumo;
    var ini = Math.max(0, i - 60);
    return (ini ? "…" : "") + p.texto.slice(ini, i + 110) + "…";
  }
  function buscar() {
    if (!posts) return;
    var termos = norm(campo.value).split(/\s+/).filter(Boolean);
    var res = posts.map(function (p) {
      var pts = 0;
      for (var i = 0; i < termos.length; i++) {
        var a = p.nt.indexOf(termos[i]) >= 0, b = p.nc.indexOf(termos[i]) >= 0;
        if (!a && !b) return null;
        pts += (a ? 10 : 0) + (b ? 1 : 0);
      }
      return { p: p, pts: pts };
    }).filter(Boolean);
    res.sort(function (a, b) { return b.pts - a.pts; });
    lista.textContent = ""; sel = 0;
    res.slice(0, 8).forEach(function (r) {
      var li = document.createElement("li"), a = document.createElement("a"),
          s = document.createElement("strong"), t = document.createElement("span");
      a.href = r.p.url; s.textContent = r.p.titulo;
      t.textContent = termos.length ? trecho(r.p, termos[0]) : r.p.resumo;
      a.append(s, t); li.appendChild(a); lista.appendChild(li);
    });
    aviso.textContent = res.length ? "" : (idioma === "en" ? "Nothing found." : "Nada encontrado.");
    marcar();
  }
  function marcar() {
    [].forEach.call(lista.children, function (li, i) {
      li.classList.toggle("sel", i === sel);
      if (i === sel) li.scrollIntoView({ block: "nearest" });
    });
  }
  document.querySelectorAll("[data-abre-busca]").forEach(function (b) { b.addEventListener("click", abrir); });
  document.addEventListener("keydown", function (e) {
    var digitando = /INPUT|TEXTAREA|SELECT/.test(document.activeElement.tagName);
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); abrir(); }
    else if (e.key === "/" && !digitando) { e.preventDefault(); abrir(); }
  });
  campo.addEventListener("input", buscar);
  campo.addEventListener("keydown", function (e) {
    var n = lista.children.length;
    if (e.key === "ArrowDown" && n) { sel = (sel + 1) % n; marcar(); e.preventDefault(); }
    else if (e.key === "ArrowUp" && n) { sel = (sel - 1 + n) % n; marcar(); e.preventDefault(); }
    else if (e.key === "Enter" && n) { e.preventDefault(); location.href = lista.children[sel].firstChild.href; }
  });
  dlg.addEventListener("click", function (e) { if (e.target === dlg) dlg.close(); });
})();
