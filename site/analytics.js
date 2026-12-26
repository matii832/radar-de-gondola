// Medición: Google Analytics 4 y píxel de Meta. Si no hay IDs en config.js, no carga nada.
// Uso desde las páginas: rgTrack('nombre_evento', {dato: valor})
(function () {
  var C = window.RG_CONFIG || {};
  window.dataLayer = window.dataLayer || [];
  window.gtag = window.gtag || function () { window.dataLayer.push(arguments); };
  if (C.ga4) {
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(C.ga4);
    document.head.appendChild(s);
    gtag('js', new Date());
    gtag('config', C.ga4, { anonymize_ip: true });
  }
  if (C.metaPixel) {
    !function (f, b, e, v, n, t, s) {
      if (f.fbq) return; n = f.fbq = function () { n.callMethod ? n.callMethod.apply(n, arguments) : n.queue.push(arguments); };
      if (!f._fbq) f._fbq = n; n.push = n; n.loaded = !0; n.version = '2.0'; n.queue = [];
      t = b.createElement(e); t.async = !0; t.src = v; s = b.getElementsByTagName(e)[0]; s.parentNode.insertBefore(t, s);
    }(window, document, 'script', 'https://connect.facebook.net/en_US/fbevents.js');
    fbq('init', C.metaPixel);
    fbq('track', 'PageView');
  }
  window.rgTrack = function (ev, params) {
    try {
      if (C.ga4) gtag('event', ev, params || {});
      if (C.metaPixel && window.fbq) fbq('trackCustom', ev, params || {});
    } catch (e) {}
  };
  window.rgSetUser = function (uid, props) {
    try {
      if (C.ga4) { gtag('config', C.ga4, { user_id: uid, anonymize_ip: true }); gtag('set', 'user_properties', props || {}); }
    } catch (e) {}
  };
  // aviso breve de medición (una sola vez por navegador)
  document.addEventListener('DOMContentLoaded', function () {
    if (!C.ga4 && !C.metaPixel) return;
    try { if (localStorage.getItem('rg_aviso_medicion')) return; } catch (e) { return; }
    var d = document.createElement('div');
    d.setAttribute('role', 'status');
    d.style.cssText = 'position:fixed;left:12px;right:12px;bottom:12px;max-width:560px;margin:0 auto;background:#14211b;color:#fff;padding:12px 14px;border-radius:12px;font:14px/1.4 system-ui,sans-serif;z-index:9999;display:flex;gap:12px;align-items:center';
    d.innerHTML = '<span style="flex:1">Medimos de forma anónima cómo se usa la página para mejorarla. <a href="privacidad.html" style="color:#f2a900">Más info</a></span><button style="background:#f2a900;border:0;border-radius:8px;padding:8px 12px;font-weight:700;cursor:pointer">Entendido</button>';
    d.querySelector('button').onclick = function () { try { localStorage.setItem('rg_aviso_medicion', '1'); } catch (e) {} d.remove(); };
    document.body.appendChild(d);
  });
})();
