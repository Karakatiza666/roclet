"""Count failed requests per request type for each executable."""
import importlib.util, sys, tempfile, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
spec = importlib.util.spec_from_file_location('t', 'tests/test-roc-server.py'); t = importlib.util.module_from_spec(spec); spec.loader.exec_module(t)
bundles, plain, site = sys.argv[1:4]
KINDS = {
    'GET page': ('/web/edit.html', {}), 'HEAD page': ('/index.html', {'method': 'HEAD'}),
    'POST page, 1-byte body': ('/index.html', {'method': 'POST', 'body': b'x'}), 'POST page, empty body': ('/index.html', {'method': 'POST', 'body': b''}),
    'GET bad token': ('/web/edit.html', {'headers': {'X-Roclet-Token': '0' * 64}}),
    'POST api list': ('/api/local/files', {'method': 'POST', 'body': b'{"action":"list"}'}),
}
with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder).resolve()
    zipfile.ZipFile(site).extractall(folder / 'site')
    project = folder / 'p'; project.mkdir(); (project / 'note.roc').write_text('a = 1')
    for name, exe in (('plain', Path(plain).resolve()), ('roc', t.build('roc', Path(bundles).resolve(), folder))):
        for mode, args in (('serve', ['serve', '.', '--no-browser', '--assets', str(folder / 'site')]), ('serve-static', ['serve-static', str(folder / 'site')])):
            with t.Server(exe, args, project) as server:
                for kind, (path, options) in KINDS.items():
                    def one(_):
                        try: return server.fetch(path, **options)[0]
                        except OSError as error: return type(error).__name__
                    with ThreadPoolExecutor(4) as pool: results = list(pool.map(one, range(150)))
                    print('DIAG', name, mode, kind, {r: results.count(r) for r in set(results)}, flush=True)
