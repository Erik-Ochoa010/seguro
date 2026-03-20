var staticCacheName = 'eventos-azteca-v1';

// Al instalar, guardamos la página principal en la memoria caché del celular/navegador
self.addEventListener('install', function(event) {
    event.waitUntil(
        caches.open(staticCacheName).then(function(cache) {
            return cache.addAll([
                '/',
            ]);
        })
    );
});

// Cuando el usuario no tiene internet, le mostramos lo que guardamos en caché
self.addEventListener('fetch', function(event) {
    event.respondWith(
        caches.match(event.request).then(function(response) {
            return response || fetch(event.request);
        })
    );
});