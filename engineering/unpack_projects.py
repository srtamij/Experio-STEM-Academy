from pathlib import Path
from zipfile import ZipFile
root=Path(__file__).resolve().parent
dest=root/'projects'
for archive in sorted((root.parent/'docs'/'downloads').glob('*.zip')):
    target=dest/archive.stem
    target.mkdir(parents=True,exist_ok=True)
    with ZipFile(archive) as z:
        for member in z.infolist():
            if not (target/member.filename).resolve().is_relative_to(target.resolve()):
                raise ValueError("Unsafe archive path: "+member.filename)
        z.extractall(target)
    print(target.name)
