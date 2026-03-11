/**
 * TravelGo – main.js
 * Global JavaScript: mobile nav toggle, misc UX helpers
 */

document.addEventListener('DOMContentLoaded', function () {

  // ── Mobile menu toggle ──────────────────────
  const menuBtn = document.getElementById('mobile-menu-btn');
  const mobileMenu = document.getElementById('mobile-menu');
  if (menuBtn && mobileMenu) {
    menuBtn.addEventListener('click', function () {
      mobileMenu.classList.toggle('hidden');
      menuBtn.setAttribute('aria-expanded', !mobileMenu.classList.contains('hidden'));
    });
    // Close on outside click
    document.addEventListener('click', function (e) {
      if (!menuBtn.contains(e.target) && !mobileMenu.contains(e.target)) {
        mobileMenu.classList.add('hidden');
      }
    });
  }

  // ── Auto-dismiss flash messages after 5s ───
  document.querySelectorAll('[class^="flash-"]').forEach(function (el) {
    setTimeout(function () {
      el.style.transition = 'opacity 0.4s';
      el.style.opacity = '0';
      setTimeout(function () { el.remove(); }, 400);
    }, 5000);
  });

  // ── Date validation helpers ──────────────────
  // Ensure check-out is always after check-in
  const checkIn = document.querySelector('input[name="check_in"]');
  const checkOut = document.querySelector('input[name="check_out"]');
  if (checkIn && checkOut) {
    checkIn.addEventListener('change', function () {
      if (checkOut.value && checkOut.value <= checkIn.value) {
        checkOut.value = '';
      }
      checkOut.min = checkIn.value;
    });
  }

  // ── Swap source/destination ───────────────────
  const swapBtn = document.getElementById('swap-cities');
  if (swapBtn) {
    swapBtn.addEventListener('click', function () {
      const src = document.querySelector('input[name="source"]');
      const dst = document.querySelector('input[name="destination"]');
      if (src && dst) {
        [src.value, dst.value] = [dst.value, src.value];
        swapBtn.style.transform = 'rotate(180deg)';
        setTimeout(() => swapBtn.style.transform = '', 300);
      }
    });
  }

  // ── Number formatting for price inputs ────────
  document.querySelectorAll('.price-display').forEach(function (el) {
    const raw = parseFloat(el.dataset.value || 0);
    el.textContent = '₹' + raw.toLocaleString('en-IN', { maximumFractionDigits: 0 });
  });

  // ── Tooltip on truncated text ──────────────────
  document.querySelectorAll('[data-tooltip]').forEach(function (el) {
    el.title = el.dataset.tooltip;
  });

});

// ── Confirm cancel bookings (backup) ──────────────
function confirmCancel(msg) {
  return window.confirm(msg || 'Cancel this booking? This cannot be undone.');
}
