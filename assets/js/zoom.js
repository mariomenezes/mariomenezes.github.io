// Clique numa figura estática (gráfico, foto, captura) para vê-la em tela cheia.
(function () {
  "use strict";
  var imgs = document.querySelectorAll(".post-content .fig:not(.anim) img");
  if (!imgs.length || !window.HTMLDialogElement) return;
  var en = document.documentElement.lang === "en";
  var dlg = document.createElement("dialog"), grande = document.createElement("img");
  dlg.className = "zoom";
  dlg.appendChild(grande);
  document.body.appendChild(dlg);
  dlg.addEventListener("click", function () { dlg.close(); });
  imgs.forEach(function (img) {
    function abrir() { grande.src = img.currentSrc || img.src; grande.alt = img.alt; dlg.showModal(); }
    img.tabIndex = 0;
    img.setAttribute("role", "button");
    img.title = en ? "Click to enlarge" : "Clique para ampliar";
    img.addEventListener("click", abrir);
    img.addEventListener("keydown", function (e) { if (e.key === "Enter") abrir(); });
  });
})();
