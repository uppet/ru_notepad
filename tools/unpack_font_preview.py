"""Extract only the four checksum-pinned executables in the delivered font preview."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

OUTER_SHA = '391c6e8dc63ffff3e70a28ef42a3ce1fdbd530e6c7f6405bfd2001768b1147d2'
ZIP_SHA = 'a2dcdad5e0e2855c79a3241ee7e036be7cf7fb02cdc86fa6668b2647eb58d4e8'
FILES = {
    'ru_notepad.exe': 'b78c3cfb9140c57b32a60246be099593a84be820567819c40679868e9b7a26bc',
    'Scintilla.dll': '423320a4d120ab235dcf8678def7062cdec8d5f9d81b5fe9d714b418083ba146',
    'Lexilla.dll': '8d59d733e66e512bee61d8aa8b49e03741bf87f9bb09a7a84b9293116134cfe9',
    'RuSyntax.dll': 'adbf712917433f5eaaa426f44ab4a90f76892d4a75ac96caeefcb6b31169167b',
}


def check(data, expected, label):
    actual = sha256(data).hexdigest()
    if actual != expected:
        raise SystemExit(f'{label}: wrong SHA-256: {actual}')
    print(f'{label}: {actual}')
    return data


def unpack(archive, output):
    wrapped = check(archive.read_bytes(), OUTER_SHA, 'Accepted Actions wrapper')
    with ZipFile(BytesIO(wrapped)) as outer:
        [inner] = (f for f in outer.namelist() if f.endswith('.zip'))
        blob = check(outer.read(inner), ZIP_SHA, 'Delivered font-preview ZIP')
    with ZipFile(BytesIO(blob)) as portable:
        binaries = {name: check(portable.read(name), digest, name)
                    for name, digest in FILES.items()}
    output.mkdir()
    for name, data in binaries.items():
        (output / name).write_bytes(data)


if __name__ == '__main__':
    unpack(Path(sys.argv[1]), Path(sys.argv[2]))
