// publish.py puts this after Unity's loader, with the list of files filled in.
// GitHub takes no file over 100 MB and Pages sends no Content-Encoding for files compressed in advance,
// so the page downloads the build in gzipped parts, joins and unpacks them itself and gives Unity the result.
{
  const files = __FILES__;
  const start = createUnityInstance, cacheName = "unity-parts", downloads = 4, attempts = 3, downloadShare = 0.9;
  const total = Object.values(files).flatMap(file => file.parts).reduce((sum, part) => sum + part.size, 0);

  // Part names carry a hash of their content, so a cached part never goes stale.
  async function openCache() {
    try {
      const cache = await caches.open(cacheName);
      const current = new Set(Object.values(files).flatMap(file => file.parts).map(part => new URL("Build/" + part.name, location.href).href));
      for (const request of await cache.keys()) if (!current.has(request.url)) await cache.delete(request);
      return cache;
    } catch { return null; }   // private windows and old browsers
  }

  async function download(part, cache, received) {
    const url = new URL("Build/" + part.name, location.href).href;
    const cached = await cache?.match(url).catch(() => null);
    if (cached) {
      const bytes = await cached.arrayBuffer();
      if (bytes.byteLength === part.size) { received(part.size); return bytes; }
    }
    for (let attempt = 1; ; attempt++) {
      let got = 0;
      try {
        const answer = await fetch(url);
        if (!answer.ok) throw new Error(`${part.name}: ${answer.status}`);
        const bytes = new Uint8Array(part.size), reader = answer.body.getReader();
        for (let step; !(step = await reader.read()).done;) {
          if (got + step.value.length > part.size) throw new Error(`${part.name}: too long`);
          bytes.set(step.value, got);
          got += step.value.length;
          received(step.value.length);
        }
        if (got !== part.size) throw new Error(`${part.name}: ${got} of ${part.size} bytes`);
        await cache?.put(url, new Response(bytes)).catch(() => { });   // no room is not an error
        return bytes;
      } catch (error) {
        received(-got);
        if (attempt === attempts) throw error;
        await new Promise(done => setTimeout(done, 1000 * attempt));
      }
    }
  }

  createUnityInstance = async (canvas, config, onProgress = () => { }) => {
    let loaded = 0;
    const received = bytes => { loaded += bytes; onProgress(downloadShare * loaded / total); };
    const cache = await openCache();

    const waiting = Object.values(files).flatMap(file => file.parts.map(part => ({ part, file })));
    for (const file of Object.values(files)) file.bytes = [];
    await Promise.all(Array.from({ length: downloads }, async () => {
      for (let next; (next = waiting.shift());) next.file.bytes[next.file.parts.indexOf(next.part)] = await download(next.part, cache, received);
    }));

    const urls = {};
    for (const [key, file] of Object.entries(files)) {
      const packed = new Blob(file.bytes);
      file.bytes = null;
      const unpacked = await new Response(packed.stream().pipeThrough(new DecompressionStream("gzip")), { headers: { "Content-Type": file.type } }).blob();
      urls[key] = URL.createObjectURL(unpacked);
    }

    // Unity would otherwise store the unpacked files again under a new name on every visit.
    const instance = await start(canvas, { ...config, ...urls, cacheControl: () => "no-store" },
                                 value => onProgress(downloadShare + (1 - downloadShare) * value));
    for (const url of Object.values(urls)) URL.revokeObjectURL(url);
    return instance;
  };
}
