(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Chuva de código Matrix no fundo
  const canvas = document.getElementById('matrix');
  if (canvas && !reduce) {
    const ctx = canvas.getContext('2d');
    const chars = '01アイウエオカキクケコサシスセソ<>{}[]=+*#$%ΣΔλ';
    const size = 16;
    let cols, drops;
    let lastW = 0;
    const resize = () => {
      if (window.innerWidth === lastW) { canvas.height = window.innerHeight; return; } // barra do celular
      lastW = window.innerWidth;
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
      cols = Math.floor(canvas.width / size);
      drops = Array.from({ length: cols }, () => Math.random() * -50);
    };
    resize();
    window.addEventListener('resize', resize);
    const draw = () => {
      ctx.fillStyle = 'rgba(0, 0, 0, 0.08)';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.font = `${size}px monospace`;
      drops.forEach((y, i) => {
        ctx.fillStyle = Math.random() > 0.975 ? '#b8ffcb' : '#00ff41';
        ctx.fillText(chars[Math.floor(Math.random() * chars.length)], i * size, y * size);
        drops[i] = y * size > canvas.height && Math.random() > 0.975 ? 0 : y + 1;
      });
    };
    setInterval(draw, 55);
  }

  // Efeito de digitação no título
  const typed = document.getElementById('typed');
  if (typed && !reduce) {
    const full = typed.dataset.text;
    typed.textContent = '';
    let i = 0;
    const tick = () => {
      typed.textContent = full.slice(0, ++i);
      if (i < full.length) setTimeout(tick, 38);
    };
    setTimeout(tick, 500);
  }

  // Elementos aparecem ao rolar + contadores animados
  const counters = (el) => el.querySelectorAll('[data-count]').forEach((b) => {
    const target = Number(b.dataset.count);
    const start = performance.now();
    const step = (t) => {
      const p = Math.min((t - start) / 1200, 1);
      b.textContent = Math.round(target * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
  });
  const io = new IntersectionObserver((entries) => entries.forEach((e) => {
    if (e.isIntersecting) {
      e.target.classList.add('in');
      counters(e.target);
      io.unobserve(e.target);
    }
  }), { threshold: 0.15 });
  document.querySelectorAll('.reveal').forEach((el) => io.observe(el));

  // Menu mobile
  const btn = document.getElementById('menuBtn');
  const menu = document.getElementById('menu');
  if (btn && menu) {
    btn.addEventListener('click', () => {
      const open = menu.classList.toggle('open');
      btn.setAttribute('aria-expanded', open);
    });
    menu.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => menu.classList.remove('open')));
  }
})();
