(() => {
  const system = matchMedia("(prefers-color-scheme: dark)");
  let mode = "auto";
  try { mode = localStorage.getItem("theme") || mode; } catch {}
  if (!["light", "dark", "auto"].includes(mode)) mode = "auto";
  function apply() {
    const dark = mode === "auto" ? system.matches : mode === "dark";
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    document.querySelector('meta[name="theme-color"]').content = dark ? "#191a19" : "#f8f7f2";
  }
  apply();
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    const select = document.querySelector("#theme");
    select.value = mode;
    select.addEventListener("change", () => {
      mode = select.value;
      apply();
      try { localStorage.setItem("theme", mode); } catch {}
    });
  });
})();

document.addEventListener('DOMContentLoaded', () => {
  const menu = document.querySelector('#menu-toggle');
  const nav = document.querySelector('#main-nav');
  function setMenu(open) {
    nav.classList.toggle('open', open);
    menu.setAttribute('aria-expanded', String(open));
    menu.setAttribute('aria-label', open ? '关闭导航' : '展开导航');
    menu.querySelector('path').setAttribute('d', open ? 'M5 5l14 14M5 19 19 5' : 'M3 8h18M3 16h18');
  }
  menu.addEventListener('click', () => {
    setMenu(!nav.classList.contains('open'));
    if (nav.classList.contains('open')) nav.querySelector('a').focus({preventScroll:true});
  });
  document.addEventListener('click', e => {
    if (!menu.contains(e.target) && nav.classList.contains('open')) setMenu(false);
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && nav.classList.contains('open')) {
      setMenu(false);
      menu.focus();
    }
  });
  document.addEventListener('focusin', e => {
    if (!menu.contains(e.target) && !nav.contains(e.target)) setMenu(false);
  });
  matchMedia('(max-width:900px)').addEventListener('change', () => setMenu(false));
  if (location.pathname !== '/') return;
  const anchors = [...nav.querySelectorAll('a[href^="/#"]')];
  const sections = anchors.map(a=>document.querySelector(a.hash));
  let queued = false;
  function paint() {
    const line = document.querySelector('.header').offsetHeight + 60;
    let index = sections.findLastIndex(el=>el.getBoundingClientRect().top<=line);
    if (scrollY+innerHeight >= document.documentElement.scrollHeight-4) index=2;
    anchors.forEach((a,i)=>{
      if(i===index) a.setAttribute('aria-current','location');
      else a.removeAttribute('aria-current');
    });
    queued=false;
  }
  addEventListener('scroll',()=>{if(!queued) requestAnimationFrame(paint);queued=true},{passive:true});
  paint();
});
