// Auto-dismiss flash messages after 4 seconds
document.addEventListener('DOMContentLoaded', function () {
  const flashes = document.querySelectorAll('.flash');
  flashes.forEach(function (flash) {
    setTimeout(function () {
      flash.style.opacity = '0';
      flash.style.transition = 'opacity 0.4s';
      setTimeout(function () { flash.remove(); }, 400);
    }, 4000);
  });
});

// ─── SIDEBAR TOGGLE (mobile) ─────────────────────────
function toggleSidebar() {
  const sidebar  = document.getElementById('sidebar');
  const overlay  = document.getElementById('sidebar-overlay');
  const hamburger = document.getElementById('hamburger');

  sidebar.classList.toggle('sidebar--open');
  overlay.classList.toggle('sidebar-overlay--visible');
  hamburger.classList.toggle('hamburger--open');
}

function closeSidebar() {
  const sidebar  = document.getElementById('sidebar');
  const overlay  = document.getElementById('sidebar-overlay');
  const hamburger = document.getElementById('hamburger');

  sidebar.classList.remove('sidebar--open');
  overlay.classList.remove('sidebar-overlay--visible');
  hamburger.classList.remove('hamburger--open');
}

// Close sidebar when a link is clicked on mobile
document.addEventListener('DOMContentLoaded', function () {
  const links = document.querySelectorAll('.sidebar__link');
  links.forEach(function (link) {
    link.addEventListener('click', function () {
      if (window.innerWidth <= 768) {
        closeSidebar();
      }
    });
  });
});