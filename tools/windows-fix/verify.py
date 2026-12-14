"""Offline release check. Only pass a trusted kit: this runs its ApplyFix.exe."""
import argparse
from io import BytesIO
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from build import HERE, NAME, ROOT, SOURCE, VERSION, digest


def require(ok, message):
    if not ok:
        raise ValueError(message)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path, help='Unmodified upstream Windows ZIP')
    cli.add_argument('--kit', type=Path, required=True, help='Trusted local repair ZIP beside SHA256SUMS.txt')
    cli.add_argument('--player', type=Path, default=ROOT/'build/Firefly', help='Tested player directory')
    args = cli.parse_args()
    original = args.archive.read_bytes()
    require(digest(original) == SOURCE, 'Upstream ZIP checksum mismatch')
    kit = args.kit.read_bytes()
    checksum = args.kit.with_name('SHA256SUMS.txt').read_text(encoding='ascii')
    require(checksum.splitlines() == [f'{digest(kit)}  {NAME}.zip'], 'Repair ZIP checksum mismatch')

    # Read known entries in memory. No archive path is used for extraction.
    docs = [HERE/'使用说明.txt', ROOT/'LICENSE', ROOT/'ASSETS.md']
    with ZipFile(BytesIO(kit)) as z:
        names = [NAME+'/ApplyFix.exe'] + [NAME+'/'+p.name for p in docs]
        require(sorted(z.namelist()) == sorted(names), 'Unexpected or duplicate kit entry')
        for path in docs:
            require(z.read(NAME+'/'+path.name) == path.read_bytes(), 'Mismatch: '+path.name)
        installer = z.read(NAME+'/ApplyFix.exe')

    with ZipFile(BytesIO(original)) as z:
        expected = {n.removeprefix('星轨伴行/'): z.read(n) for n in z.namelist()}
    require(len(expected) == 21, 'Unexpected upstream file count')
    for name in ('AstralCompanion.exe', 'web/ambient.js'):
        require(name in expected, 'Missing upstream file: '+name)
        expected[name] = (args.player/name).read_bytes()
    expected[f'V{VERSION}-修复说明.txt'] = docs[0].read_bytes()

    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        exe = root/'ApplyFix.exe'
        exe.write_bytes(installer)
        out = root/f'AstralCompanion-V{VERSION}'
        source = root/'input.zip'

        def run(label, payload, code):
            source.write_bytes(payload)
            status = subprocess.run([exe, '--offline', source], cwd=root, timeout=60,
                                    creationflags=subprocess.CREATE_NO_WINDOW).returncode
            require(status == code, f'{label}: unexpected exit code {status}')
            require(source.read_bytes() == payload, label+': input modified')
            require(not list(root.glob('work-*')), label+': leftover staging folder')

        def compare():
            files = {p.relative_to(out).as_posix(): p.read_bytes()
                     for p in out.rglob('*') if p.is_file()}
            require(files.keys() == expected.keys(), 'Missing or extra installed files')
            for name, data in expected.items():
                require(files[name] == data, 'Installed file mismatch: '+name)

        run('wrong ZIP', kit, 1)
        require(not out.exists(), 'Wrong ZIP produced output')
        damaged = bytearray(original)
        damaged[len(damaged)//2] ^= 1
        run('damaged ZIP', damaged, 1)
        require(not out.exists(), 'Damaged ZIP produced output')
        run('clean install', original, 0)
        compare()
        run('existing directory', original, 1)
        compare()
    print('PASS: SHA-256, 19 original files, player, ambient.js, notes, wrong/damaged ZIP and repeat install')


if __name__ == '__main__':
    main()
