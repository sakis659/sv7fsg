/* Για τις σελίδες που φτιάχνει το build.py (/dx/ και /security/): μενού, γλώσσα, κατάσταση, αρχείο.
   Γράφεται με το χέρι, το build.py δεν το πειράζει. */
(function () {
  var $ = function (s) { return document.querySelector(s); }, all = function (s) { return [].slice.call(document.querySelectorAll(s)); };
  var lang = "en", stored, q = new URLSearchParams(location.search).get("lang");
  try { stored = localStorage.getItem("lang"); } catch (e) {}
  if (stored === "el" || stored === "en") lang = stored; else if (q === "el") lang = "el";

  /* ---------- Μενού στο κινητό ---------- */
  var btn = $("#menubtn"), links = $("#navlinks");
  function menu(open) { btn.setAttribute("aria-expanded", open); links.classList.toggle("open", open); }
  btn.onclick = function () { menu(btn.getAttribute("aria-expanded") !== "true"); };
  document.addEventListener("click", function (e) { if (!e.target.closest(".top")) menu(false); });
  document.addEventListener("keydown", function (e) { if (e.key === "Escape" && links.classList.contains("open")) { menu(false); btn.focus(); } });

  /* ---------- Κατάσταση είδησης ---------- */
  var today = new Date(); today.setUTCHours(0, 0, 0, 0);
  function state(el) {
    var s = el.dataset.s, e = el.dataset.e || s;
    if (!e) return "soon";
    if (new Date(e + "T00:00:00Z") < today) return "done";
    return !s || new Date(s + "T00:00:00Z") <= today ? "live" : "soon";
  }
  var st = $("#st");
  function showStatus() {
    if (!st || !(st.dataset.s || st.dataset.e)) return;
    var k = state(st), el = lang === "el", d = Math.round((new Date(st.dataset.s + "T00:00:00Z") - today) / 864e5);
    st.className = "status " + k; st.hidden = false;
    st.textContent = k === "done" ? (el ? "Ολοκληρώθηκε" : "Completed") : k === "live" ? (el ? "Στον αέρα τώρα" : "Active now")
      : d === 1 ? (el ? "Ξεκινά αύριο" : "Starts tomorrow") : el ? "Σε " + d + " μέρες" : "Starts in " + d + " days";
  }

  /* ---------- Αρχείο /dx/: καρτέλες, είδος, αναζήτηση ---------- */
  var box = $("#q"), type = $("#type"), tabs = all("#tabs button"), groups = all(".group"), tab = "live";
  var norm = function (t) { return t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, ""); };
  function filter() {
    if (!box) return;
    var words = norm(box.value).split(/\s+/).filter(Boolean), total = 0;
    groups.forEach(function (g) {
      var n = 0;
      all("#" + g.id + " li").forEach(function (li) {
        var hay = norm(li.textContent + " " + (li.dataset.find || ""));
        var ok = (!type.value || li.dataset.type === type.value) && words.every(function (w) { return hay.indexOf(w) >= 0; });
        li.hidden = !ok; if (ok) n++;
      });
      // με αναζήτηση φαίνονται όλες οι ομάδες, αλλιώς μόνο η επιλεγμένη καρτέλα
      var show = words.length ? n > 0 : g.id === tab;
      g.hidden = !show; if (show) total += n;
      tabs.forEach(function (b) { if (b.dataset.g === g.id) { b.lastChild.textContent = n; b.setAttribute("aria-pressed", !words.length && g.id === tab); } });
    });
    $("#none").hidden = total > 0;
  }
  if (box) {
    $("#tools").hidden = false;
    // Η σελίδα φτιάχνεται μία φορά τη μέρα: όσα άλλαξαν κατάσταση από τότε πάνε στη σωστή ομάδα
    groups.forEach(function (g) { all("#" + g.id + " li").forEach(function (li) { var k = state(li); if (k !== g.id) $("#" + k + " ul").prepend(li); }); });
    box.oninput = type.onchange = filter;
    tabs.forEach(function (b) { b.onclick = function () { tab = b.dataset.g; box.value = ""; filter(); }; });
  }

  /* ---------- Γλώσσα: κάθε στοιχείο με data-el έχει το ελληνικό του κείμενο ---------- */
  function translate() {
    document.documentElement.lang = lang;
    all("[data-el]").forEach(function (x) {
      if (x.dataset.en === undefined) x.dataset.en = x.textContent;
      x.textContent = lang === "el" ? x.dataset.el : x.dataset.en;
    });
    all(".lang button").forEach(function (b) { b.classList.toggle("act", b.dataset.lang === lang); b.setAttribute("aria-pressed", b.dataset.lang === lang); });
    showStatus(); filter();
  }
  all(".lang button").forEach(function (b) {
    b.onclick = function () { lang = b.dataset.lang; try { localStorage.setItem("lang", lang); } catch (e) {} translate(); };
  });
  translate();
})();
