// TaskFlow — main.js
// Handles WebSocket connection + toast notifications

(function () {
  // Only connect WebSocket when user is logged in (navbar present)
  if (!document.querySelector('.navbar')) return;

  const socket = io();

  socket.on('connect', () => {
    console.log('[TaskFlow] WebSocket connected');
  });

  // ── Toast helper ─────────────────────────────────────────────────────────────
  let toastTimer = null;

  function showToast(icon, message) {
    const toast = document.getElementById('ws-toast');
    if (!toast) return;
    toast.innerHTML = `<strong>${icon}</strong> ${message}`;
    toast.classList.remove('hidden');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.add('hidden'), 3500);
  }

  // ── WebSocket events ──────────────────────────────────────────────────────────
  socket.on('task_added', data => {
    showToast('⚡', `New task added: "${data.task.title}"`);
    // If we're on the dashboard, refresh the task list
    if (typeof loadTasks === 'function') { loadTasks(window.currentFilter || 'all'); loadStats(); }
  });

  socket.on('task_updated', data => {
    showToast('🪔', `Task updated: "${data.task.title}"`);
    if (typeof loadTasks === 'function') { loadTasks(window.currentFilter || 'all'); loadStats(); }
  });

  socket.on('task_deleted', data => {
    showToast('🌺', `Task deleted successfully!`);
    if (typeof loadTasks === 'function') { loadTasks(window.currentFilter || 'all'); loadStats(); }
  });

  socket.on('disconnect', () => {
    showToast('⚠️', 'Connection lost — reconnecting...');
  });

  socket.on('reconnect', () => {
    showToast('⚡', 'Connection restored!');
  });
})();
