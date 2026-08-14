// ===== Mobile nav toggle =====
const navToggle = document.getElementById('navToggle');
const navLinks = document.getElementById('navLinks');
if (navToggle && navLinks) {
  navToggle.addEventListener('click', () => {
    const isOpen = navLinks.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', isOpen);
  });
}

// ===== Menu page: category tabs =====
const menuTabs = document.getElementById('menuTabs');
if (menuTabs) {
  const buttons = menuTabs.querySelectorAll('button');
  buttons.forEach(btn => {
    btn.addEventListener('click', () => {
      buttons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const target = document.getElementById(btn.dataset.target);
      if (target) target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
}

// ===== Gallery page: filters =====
const galleryFilters = document.getElementById('galleryFilters');
const galleryGrid = document.getElementById('galleryGrid');
if (galleryFilters && galleryGrid) {
  const filterButtons = galleryFilters.querySelectorAll('button');
  const items = galleryGrid.querySelectorAll('.gallery-item');
  filterButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      filterButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const filter = btn.dataset.filter;
      items.forEach(item => {
        const show = filter === 'all' || item.dataset.cat === filter;
        item.style.display = show ? '' : 'none';
      });
    });
  });
}

// ===== Gallery page: lightbox =====
const lightbox = document.getElementById('lightbox');
const lightboxPanel = document.getElementById('lightboxPanel');
const lightboxCaption = document.getElementById('lightboxCaption');
const lightboxClose = document.getElementById('lightboxClose');

function openLightbox(item) {
  if (!lightbox) return;
  const g1 = getComputedStyle(item).getPropertyValue('--g1');
  const g2 = getComputedStyle(item).getPropertyValue('--g2');
  lightboxPanel.style.setProperty('--g1', g1);
  lightboxPanel.style.setProperty('--g2', g2);
  lightboxCaption.textContent = item.dataset.caption || '';
  lightbox.classList.add('open');
}
function closeLightbox() {
  lightbox && lightbox.classList.remove('open');
}

if (galleryGrid) {
  galleryGrid.querySelectorAll('.gallery-item').forEach(item => {
    item.addEventListener('click', () => openLightbox(item));
    item.addEventListener('keypress', e => {
      if (e.key === 'Enter' || e.key === ' ') openLightbox(item);
    });
  });
}
if (lightboxClose) lightboxClose.addEventListener('click', closeLightbox);
if (lightbox) {
  lightbox.addEventListener('click', e => {
    if (e.target === lightbox) closeLightbox();
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape') closeLightbox();
  });
}
// Scroll reveal animation
document.addEventListener('DOMContentLoaded', () => {
  const revealEls = document.querySelectorAll('.reveal');
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.15 });

  revealEls.forEach(el => observer.observe(el));
});
// Dark mode toggle
(function() {
  const root = document.documentElement;
  const saved = localStorage.getItem('aura-theme');
  if (saved === 'dark') {
    root.setAttribute('data-theme', 'dark');
  }

  document.addEventListener('DOMContentLoaded', () => {
    const toggleBtn = document.getElementById('theme-toggle');
    if (!toggleBtn) return;

    toggleBtn.addEventListener('click', () => {
      const isDark = root.getAttribute('data-theme') === 'dark';
      if (isDark) {
        root.removeAttribute('data-theme');
        localStorage.setItem('aura-theme', 'light');
      } else {
        root.setAttribute('data-theme', 'dark');
        localStorage.setItem('aura-theme', 'dark');
      }
    });
  });
})();