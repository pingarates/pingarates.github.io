// Muchos Mundos: modo oscuro, calendario de entradas y buscador.
(function () {
  var raiz = document.documentElement;

  // Modo claro / oscuro (se recuerda en el navegador).
  var boton = document.getElementById('cambiar-tema');
  if (boton) boton.addEventListener('click', function () {
    var oscuro = raiz.dataset.tema ? raiz.dataset.tema === 'oscuro'
      : matchMedia('(prefers-color-scheme: dark)').matches;
    raiz.dataset.tema = oscuro ? 'claro' : 'oscuro';
    try { localStorage.setItem('tema', raiz.dataset.tema); } catch (e) {}
  });

  var MESES = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto',
    'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];

  function el(etiqueta, clase, texto) {
    var n = document.createElement(etiqueta);
    if (clase) n.className = clase;
    if (texto != null) n.textContent = texto;
    return n;
  }

  // Calendario: días con entradas enlazados.
  var cal = document.getElementById('calendario');
  if (cal) fetch('/entradas.json').then(function (r) { return r.json(); }).then(function (entradas) {
    var porDia = {};
    entradas.forEach(function (e) { (porDia[e.f] = porDia[e.f] || []).push(e); });
    var hoy = new Date();
    var ultima = entradas.length ? new Date(entradas[0].f + 'T12:00') : hoy;
    var ano = ultima.getFullYear(), mes = ultima.getMonth();

    function pintar() {
      cal.textContent = '';
      var cab = el('div', 'cal-cab');
      var ant = el('button', null, '‹'); ant.type = 'button'; ant.setAttribute('aria-label', 'Mes anterior');
      var sig = el('button', null, '›'); sig.type = 'button'; sig.setAttribute('aria-label', 'Mes siguiente');
      ant.onclick = function () { mes--; if (mes < 0) { mes = 11; ano--; } pintar(); };
      sig.onclick = function () { mes++; if (mes > 11) { mes = 0; ano++; } pintar(); };
      cab.append(ant, el('h2', null, MESES[mes] + ' ' + ano), sig);
      var rej = el('div', 'cal');
      ['L', 'M', 'X', 'J', 'V', 'S', 'D'].forEach(function (d) { rej.append(el('span', 'dia-sem', d)); });
      var hueco = (new Date(ano, mes, 1).getDay() + 6) % 7;
      for (var i = 0; i < hueco; i++) rej.append(el('span'));
      var dias = new Date(ano, mes + 1, 0).getDate();
      for (var d = 1; d <= dias; d++) {
        var clave = ano + '-' + String(mes + 1).padStart(2, '0') + '-' + String(d).padStart(2, '0');
        var lista = porDia[clave], celda;
        if (lista) {
          celda = el('a', 'dia', d); celda.href = lista[0].u;
          celda.title = lista.map(function (e) { return e.t; }).join(' · ');
        } else celda = el('span', 'dia', d);
        if (ano === hoy.getFullYear() && mes === hoy.getMonth() && d === hoy.getDate()) celda.className += ' hoy';
        rej.append(celda);
      }
      cal.append(cab, rej, el('p', 'cal-nota', 'Los días en azul tienen entradas.'));
    }
    pintar();
  }).catch(function () { cal.hidden = true; });

  // Buscador.
  var q = document.getElementById('q');
  if (q) {
    var res = document.getElementById('resultados'), indice = [];
    function norm(s) { return (s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase(); }
    fetch('/indice-busqueda.json').then(function (r) { return r.json(); }).then(function (d) {
      indice = d; var p = new URLSearchParams(location.search).get('q'); if (p) { q.value = p; buscar(); }
    });
    function buscar() {
      var t = norm(q.value).split(/\s+/).filter(Boolean);
      res.textContent = '';
      if (!t.length) return;
      var hallados = indice.filter(function (e) {
        var texto = norm([e.t, e.r, e.e.join(' '), e.x].join(' '));
        return t.every(function (p) { return texto.indexOf(p) >= 0; });
      });
      if (!hallados.length) { res.append(el('p', 'noticia', 'No hay resultados.')); return; }
      hallados.slice(0, 40).forEach(function (e) {
        var a = el('a', 'noticia'); a.href = e.u;
        var tx = el('span', 'noticia-texto'); tx.append(el('strong', null, e.t));
        if (e.r) tx.append(el('span', 'tenue bloque-texto', e.r));
        a.append(el('span', 'noticia-fecha', e.f), tx);
        res.append(a);
      });
    }
    q.addEventListener('input', buscar);
  }
})();

// Filtro por sector en /infraestructuras/
(function () {
  var botones = document.querySelectorAll('.chip-filtro');
  if (!botones.length) return;
  botones.forEach(function (b) {
    b.addEventListener('click', function () {
      var s = b.getAttribute('data-sector');
      botones.forEach(function (x) { x.classList.toggle('activo', x === b); });
      document.querySelectorAll('.bloque-infra').forEach(function (bloque) {
        var visibles = 0;
        bloque.querySelectorAll('.reto').forEach(function (t) {
          var ok = !s || (' ' + t.getAttribute('data-sectores') + ' ').indexOf(' ' + s + ' ') >= 0;
          t.hidden = !ok; if (ok) visibles++;
        });
        bloque.hidden = !visibles;
      });
    });
  });
})();
