// Registro con mail, prueba gratis de 3 días y guardado de "Mis productos" en la nube (Firebase).
// Si firebase-config.js no tiene datos, el panel funciona sin registro (modo local).
const DIAS_PRUEBA = 3;
const V = '10.12.2';
const C = window.RG_FIREBASE;
const $ = id => document.getElementById(id);
const track = (e, p) => window.rgTrack && window.rgTrack(e, p);

const api = { activo: false, ready: null, saveState: () => {}, logout: () => {} };
window.RG_AUTH = api;

function css() {
  const s = document.createElement('style');
  s.textContent = `#rgGate{position:fixed;inset:0;background:rgba(15,61,46,.96);z-index:5000;display:flex;align-items:center;justify-content:center;padding:16px;overflow:auto}
#rgGate .card{background:#fff;border-radius:18px;max-width:440px;width:100%;padding:26px;box-shadow:0 20px 60px rgba(0,0,0,.35);font:15px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,Arial,sans-serif;color:#14211b}
#rgGate h2{margin:0 0 4px;font-size:24px}#rgGate p{margin:6px 0}#rgGate .muted{color:#5d6b63;font-size:13px}
#rgGate input{width:100%;padding:12px;border:1px solid #cfc8b8;border-radius:10px;font:inherit;font-size:16px;margin:6px 0}
#rgGate button.main{width:100%;background:#f2a900;border:0;border-radius:10px;padding:13px;font:inherit;font-weight:800;cursor:pointer;margin-top:8px;min-height:46px}
#rgGate .tabs{display:flex;gap:6px;margin:14px 0 6px}#rgGate .tabs button{flex:1;border:1px solid #cfc8b8;background:#fff;border-radius:999px;padding:9px;font:inherit;cursor:pointer}
#rgGate .tabs button.on{background:#0f3d2e;color:#fff;border-color:#0f3d2e}
#rgGate .err{color:#c2410c;font-size:14px;min-height:20px;margin-top:6px}#rgGate a{color:#0f3d2e}
#rgGate .logo{font-weight:800;color:#0f3d2e;display:flex;gap:8px;align-items:center;margin-bottom:10px}
#rgGate .logo i{width:18px;height:18px;border-radius:50%;border:3px solid #f2a900;display:inline-block}
.rgUser{display:flex;gap:8px;align-items:center;font-size:13px}.rgUser[hidden]{display:none}.rgUser button{background:transparent;border:1px solid rgba(255,255,255,.4);color:#fff;border-radius:999px;padding:5px 10px;cursor:pointer;font:inherit}`;
  document.head.appendChild(s);
}

function gate(html) {
  let g = $('rgGate');
  if (!g) { g = document.createElement('div'); g.id = 'rgGate'; document.body.appendChild(g); }
  g.innerHTML = '<div class="card"><div class="logo"><i></i>Radar de Góndola</div>' + html + '</div>';
  g.hidden = false;
  return g;
}

const msgError = e => {
  const c = (e && e.code) || '';
  if (c.includes('email-already-in-use')) return 'Ese mail ya tiene cuenta. Entrá con "Ingresar".';
  if (c.includes('invalid-email')) return 'El mail no es válido.';
  if (c.includes('weak-password')) return 'La contraseña tiene que tener al menos 6 caracteres.';
  if (c.includes('invalid-credential') || c.includes('wrong-password') || c.includes('user-not-found')) return 'Mail o contraseña incorrectos.';
  if (c.includes('too-many-requests')) return 'Demasiados intentos. Probá en unos minutos.';
  if (c.includes('network')) return 'Sin conexión. Revisá internet y probá de nuevo.';
  return 'No se pudo completar. Probá de nuevo.';
};

async function iniciar() {
  if (!C || !C.apiKey) return null;
  api.activo = true;
  css();
  const [{ initializeApp }, A, F] = await Promise.all([
    import(`https://www.gstatic.com/firebasejs/${V}/firebase-app.js`),
    import(`https://www.gstatic.com/firebasejs/${V}/firebase-auth.js`),
    import(`https://www.gstatic.com/firebasejs/${V}/firebase-firestore.js`)
  ]);
  const app = initializeApp(C);
  const auth = A.getAuth(app);
  A.setPersistence(auth, A.browserLocalPersistence).catch(() => {});
  const db = F.getFirestore(app);

  function formulario(modo) {
    const reg = modo === 'registro';
    const g = gate(`<h2>${reg ? 'Probá gratis 3 días' : 'Ingresá a tu panel'}</h2>
      <p class="muted">${reg ? 'Creá tu cuenta con tu mail. Sin tarjeta.' : 'Con el mail y la contraseña con los que te registraste.'}</p>
      <div class="tabs"><button type="button" id="tR" class="${reg ? 'on' : ''}">Crear cuenta</button><button type="button" id="tI" class="${reg ? '' : 'on'}">Ingresar</button></div>
      <form id="fG">
        ${reg ? '<input id="gCom" placeholder="Nombre del comercio" autocomplete="organization" required>' : ''}
        <input id="gMail" type="email" placeholder="Tu mail" autocomplete="email" required>
        <input id="gPass" type="password" placeholder="${reg ? 'Elegí una contraseña (mín. 6)' : 'Contraseña'}" autocomplete="${reg ? 'new-password' : 'current-password'}" required minlength="6">
        ${reg ? '<input id="gTel" type="tel" placeholder="WhatsApp (opcional, para avisos)" autocomplete="tel">' : ''}
        <button class="main" type="submit">${reg ? 'Empezar prueba gratis' : 'Ingresar'}</button>
        <div class="err" id="gErr"></div>
      </form>
      ${reg ? '<p class="muted">Al registrarte aceptás los <a href="terminos.html" target="_blank">Términos de uso</a> y la <a href="privacidad.html" target="_blank">Política de privacidad</a>.</p>' : '<p class="muted"><a href="#" id="gOlv">Olvidé mi contraseña</a></p>'}`);
    g.querySelector('#tR').onclick = () => formulario('registro');
    g.querySelector('#tI').onclick = () => formulario('ingreso');
    const olv = g.querySelector('#gOlv');
    if (olv) olv.onclick = async ev => {
      ev.preventDefault();
      const m = $('gMail').value.trim();
      if (!m) { $('gErr').textContent = 'Escribí tu mail arriba y tocá de nuevo "Olvidé mi contraseña".'; return; }
      try { await A.sendPasswordResetEmail(auth, m); $('gErr').style.color = '#15803d'; $('gErr').textContent = 'Te enviamos un mail para cambiar la contraseña (revisá también spam).'; }
      catch (e) { $('gErr').textContent = msgError(e); }
    };
    g.querySelector('#fG').onsubmit = async ev => {
      ev.preventDefault();
      const btn = g.querySelector('button.main'); btn.disabled = true; $('gErr').textContent = '';
      const mail = $('gMail').value.trim(), pass = $('gPass').value;
      try {
        if (reg) {
          const cred = await A.createUserWithEmailAndPassword(auth, mail, pass);
          await F.setDoc(F.doc(db, 'usuarios', cred.user.uid), {
            email: mail, comercio: $('gCom').value.trim(), telefono: ($('gTel').value || '').trim(),
            plan: 'prueba', pruebaInicio: F.serverTimestamp(), creado: F.serverTimestamp(), estado: null
          });
          A.sendEmailVerification(cred.user).catch(() => {});
          track('registro', { metodo: 'mail' });
          track('sign_up', { method: 'email' });
        } else {
          await A.signInWithEmailAndPassword(auth, mail, pass);
          track('login', { method: 'email' });
        }
      } catch (e) { $('gErr').textContent = msgError(e); btn.disabled = false; }
    };
  }

  function vencida(perfil) {
    track('prueba_vencida', { dias: DIAS_PRUEBA });
    gate(`<h2>Tu prueba gratis terminó</h2>
      <p>Usaste los ${DIAS_PRUEBA} días de prueba de Radar de Góndola. Tus productos y precios quedan guardados.</p>
      <p>Para seguir viendo los precios de tu zona todos los días, activá el Plan Comercio.</p>
      <button class="main" type="button" id="gPlan">Quiero el Plan Comercio</button>
      <p class="muted" id="gPlanMsg"></p>
      <p class="muted"><a href="#" id="gSalir">Salir</a></p>`);
    $('gPlan').onclick = () => { track('quiere_plan'); $('gPlanMsg').textContent = 'Listo, registramos tu interés con ' + (perfil.email || 'tu mail') + '. Te vamos a contactar para activarlo.'; F.setDoc(F.doc(db, 'usuarios', auth.currentUser.uid), { quierePlan: F.serverTimestamp() }, { merge: true }).catch(() => {}); };
    $('gSalir').onclick = e => { e.preventDefault(); A.signOut(auth); };
  }

  let tSave = null;
  api.saveState = st => {
    if (!auth.currentUser) return;
    clearTimeout(tSave);
    tSave = setTimeout(() => {
      const limpio = JSON.parse(JSON.stringify(st));
      F.setDoc(F.doc(db, 'usuarios', auth.currentUser.uid), { estado: limpio, actualizado: F.serverTimestamp() }, { merge: true }).catch(() => {});
    }, 1200);
  };
  api.logout = () => A.signOut(auth);

  return new Promise(resolve => {
    let resuelto = false;
    A.onAuthStateChanged(auth, async user => {
      if (!user) { if (resuelto) location.reload(); formulario('registro'); return; }
      let snap = await F.getDoc(F.doc(db, 'usuarios', user.uid));
      if (!snap.exists() || !snap.data().pruebaInicio) {
        // el documento se escribe justo después del alta: esperar un instante
        await new Promise(r => setTimeout(r, 1200));
        snap = await F.getDoc(F.doc(db, 'usuarios', user.uid));
      }
      const perfil = snap.exists() ? snap.data() : { email: user.email, plan: 'prueba' };
      const inicio = perfil.pruebaInicio && perfil.pruebaInicio.toDate ? perfil.pruebaInicio.toDate() : new Date();
      const usados = (Date.now() - inicio.getTime()) / 86400000;
      const quedan = Math.max(0, Math.ceil(DIAS_PRUEBA - usados));
      if (window.rgSetUser) window.rgSetUser(user.uid, { plan: perfil.plan || 'prueba' });
      if (perfil.plan !== 'pago' && usados >= DIAS_PRUEBA) { vencida(perfil); return; }
      if (perfil.plan !== 'pago') track('prueba_activa', { dia: Math.min(DIAS_PRUEBA, Math.floor(usados) + 1), quedan });
      const g = $('rgGate'); if (g) g.hidden = true;
      if (resuelto) return;
      resuelto = true;
      resolve({ uid: user.uid, email: user.email, perfil, quedan, pago: perfil.plan === 'pago' });
    });
  });
}

api.ready = iniciar().catch(e => { console.warn('auth', e); return null; });
window.dispatchEvent(new Event('rg-auth-loaded'));
