import sys,json,hashlib,zipfile,io,tempfile
from pathlib import Path
import windows_ci as ci
import gui_directory_search as gui
pins={'accepted':'21c53eb51343645a8e4370f0bcde3e675ff4df6f3c2e982217a80af0023dc5d9','diagnostic':'94dd5037348a5d7fa6c765a525a3814043b66a9619ca21efe36f46dbf461faeb'}
def sha(b):return hashlib.sha256(b).hexdigest()
out=Path('directory-ab-evidence')
out.mkdir()
all_passed=True
with tempfile.TemporaryDirectory(prefix='dir-ab-') as d:
    root=Path(d)
    expected={}
    for label in pins:
        b=Path(label+'.zip').read_bytes()
        assert sha(b)==pins[label]
        z=zipfile.ZipFile(io.BytesIO(b))
        if label=='accepted':
            receipt=json.loads(z.read(next(n for n in z.namelist() if n.endswith('.receipt.json'))))
            b=z.read(next(n for n in z.namelist() if n.endswith('.zip')))
            assert sha(b)==receipt['zip']['sha256']
            z=zipfile.ZipFile(io.BytesIO(b))
        (root/label).mkdir()
        expected[label]={}
        for name in ci.portable.RUNTIME_NAMES:
            data=z.read(name)
            (root/label/name).write_bytes(data)
            expected[label][name]=sha(data)
        if label=='accepted':
            assert expected[label]==receipt['runtime_sha256']
    for n,label in enumerate(('accepted','diagnostic','diagnostic','accepted')):
        tag=f'{n}-{label}'
        g=root/tag
        g.mkdir()
        e=out/tag
        e.mkdir()
        try:
            result=gui.run(ci.Windows(),root/label,g,e)
        except Exception as exc:
            result={'passed':False,'error':str(exc)}
        result.update(runtime_sha256=expected[label],wrapper_sha256=pins[label])
        (e/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(tag, result.get('passed'), result.get('error'), flush=True)
        all_passed &= bool(result.get('passed'))
raise SystemExit(0 if all_passed else 1)
