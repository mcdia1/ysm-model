"""Bundle source, pack, previews and test evidence. Reopen and compare both archives."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import io,hashlib
from PIL import Image
root=Path(__file__).resolve().parents[1]
out=root.parent/'Chihaya_Anon_YSM_Project.zip'
files=[f for f in sorted(root.rglob('*')) if f.is_file() and '__pycache__' not in f.parts and f.suffix not in {'.pyc','.so'} and not f.name.startswith('.')]
for f in files:
    if f.suffix in ('.png','.jpg','.gif'):
        with Image.open(f) as im:
            for i in range(getattr(im,'n_frames',1)):
                im.seek(i);im.load()
            if f.suffix=='.gif':assert im.n_frames=={'turntable':72,'walk':24}[f.stem]
with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=9) as a:
    for f in files:a.write(f,'project/'+f.relative_to(root).as_posix())
with ZipFile(out) as a:
    assert not a.testzip()
    assert len(files)==len(set(a.namelist()))==len(a.namelist())
    for f in files:assert a.read('project/'+f.relative_to(root).as_posix())==f.read_bytes()
    with ZipFile(io.BytesIO(a.read('project/dist/chihaya_anon_mygo.zip'))) as z:
        assert z.testzip() is None and len(z.namelist())==8
        for name in z.namelist():assert z.read(name)==a.read('project/pack/chihaya_anon_mygo/'+name)
print(out,len(files),'files',out.stat().st_size,'bytes')
print('SHA256',hashlib.sha256(out.read_bytes()).hexdigest())
