# Kirovohrad, 8 January 1944

A 3D reconstruction of Velyka Perspektyvna Street as it stood after the battle for the city, made from period photographs.
It is made for desktop browsers and is not published yet; until then a placeholder page is at https://unitydev-ai.github.io/kirovohrad-1944/

3D-реконструкція вулиці Великої Перспективної після боїв за місто, зроблена за історичними фотографіями.
Розрахована на браузер на комп'ютері. Сцену ще не опубліковано.

This repository holds only the published site. The branch `gh-pages` is what visitors see; it is a single commit that every release replaces, so old builds do not pile up in the history.

## Publishing a build

```
python tools/publish.py path/to/Builds/Web site
```

GitHub takes no file over 100 MB, and Pages sends no `Content-Encoding` for files compressed in advance. So `publish.py` cuts the gzipped build into parts of 20 MB, and `tools/parts.js`, which it adds to Unity's loader, joins and unpacks them in the browser. Downloaded parts stay in the browser's cache, and the next release downloads only the parts that changed.

`pages/` is added to every release: `photos.html` lists the photographs with their sources and tells rights holders where to write.

`placeholder/` is the page shown until the first release.

## Photographs

The photographs come from open sources and belong to their authors. If you hold the rights to one, please [open an issue](https://github.com/unitydev-ai/kirovohrad-1944/issues/new) and it will be credited, replaced or removed.

The fonts are Sofia Sans, under the SIL Open Font License (`placeholder/SofiaSans-OFL.txt`).
