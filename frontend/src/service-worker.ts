/// <reference lib="webworker" />
// Exists so timers can notify on Android (registration.showNotification). No caching.
const worker = self as unknown as ServiceWorkerGlobalScope;

worker.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil(
    worker.clients.matchAll({ type: 'window' }).then((windows) => windows[0]?.focus())
  );
});
