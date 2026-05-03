// Content type filter (전체 / 웹코믹 / 웹소설)
function setupTypeFilter() {
  const buttons = document.querySelectorAll('.seg-btn[data-type-filter]');
  const grid = document.querySelector('.grid');
  if (!grid) return;
  buttons.forEach(btn => {
    btn.addEventListener('click', () => {
      buttons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const v = btn.dataset.typeFilter;
      grid.classList.remove('hide-comic', 'hide-novel');
      if (v === 'webcomic') grid.classList.add('hide-novel');
      if (v === 'webnovel') grid.classList.add('hide-comic');
    });
  });
}

// "+N개 펼치기" toggles
function setupExpand() {
  document.querySelectorAll('.more').forEach(btn => {
    btn.addEventListener('click', () => {
      const section = btn.closest('.section');
      if (!section) return;
      section.querySelectorAll('.item.hidden-extra').forEach(it => it.classList.remove('hidden-extra'));
      btn.style.display = 'none';
    });
  });
}

document.addEventListener('DOMContentLoaded', () => {
  setupTypeFilter();
  setupExpand();
});
