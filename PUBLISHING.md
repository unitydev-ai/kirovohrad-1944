# Publishing a build

This repository holds only the published site. The branch `gh-pages` is what visitors see; it is a single commit that every release replaces, so old builds do not pile up in the history.

```
python tools/publish.py path/to/Builds/Web site
```

GitHub takes no file over 100 MB, and Pages sends no `Content-Encoding` for files compressed in advance. So `publish.py` cuts the gzipped build into parts of 20 MB, and `tools/parts.js`, which it adds to Unity's loader, joins and unpacks them in the browser. Downloaded parts stay in the browser's cache, and the next release downloads only the parts that changed.

`pages/` is added to every release: `photos.html` lists the photographs with their sources and tells rights holders where to write.

`pages/card.jpg` is the picture that messengers show for a link to the site; `tools/preview.html` holds its tags, which `publish.py` adds to the pages.

`placeholder/` is the page to show when the scene has to be taken down.
