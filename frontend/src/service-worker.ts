/// <reference lib="webworker" />
// Exists so timers can notify on Android (registration.showNotification), and to receive shares
// (manifest `share_target`). No caching of the app.
const worker = self as unknown as ServiceWorkerGlobalScope;

// A just-installed PWA must handle its first share without a reload.
worker.addEventListener('install', () => void worker.skipWaiting());
worker.addEventListener('activate', (event) => event.waitUntil(worker.clients.claim()));

// Android posts the share here. It never reaches the server: the form waits in the Cache API until
// /import (capture-landing.svelte) reads it and the user taps "Importieren".
worker.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'POST' || url.pathname !== '/share-target') return;
  event.respondWith(
    (async () => {
      const form = await event.request.formData();
      await caches.delete('share');
      await (await caches.open('share')).put('/shared', new Response(form));
      return Response.redirect(new URL('/import?share=1', url).href, 303);
    })()
  );
});

worker.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil(
    worker.clients.matchAll({ type: 'window' }).then((windows) => windows[0]?.focus())
  );
});
