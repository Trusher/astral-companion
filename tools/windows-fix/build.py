"""Make the community Windows repair kit from a clean build and the verified upstream ZIP."""
import argparse
from hashlib import sha256
from io import BytesIO
import os
from pathlib import Path
from struct import unpack_from
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = '3b286e8a13276e05230b651f0be1c4edc2b613fdf5a08561d5d8198e42d8ce24'
VERSION = '4.5'
NAME = f'AstralCompanion-Windows-Fix-v{VERSION}-x64'


def split_player(old, new):
    """Omit the complete icon range. Each icon must come from the original player."""
    ico = (ROOT / 'src/windows/Firefly.ico').read_bytes()
    count, = unpack_from('<H', ico, 4)
    spans = []
    for i in range(count):
        size, offset = unpack_from('<II', ico, 14 + 16*i)
        data = ico[offset:offset+size]
        if len(data) != size or old.count(data) != 1 or new.count(data) != 1:
            raise ValueError('Unexpected icon resource')
        spans.append((new.index(data), old.index(data), size))
    start, src, _ = min(spans)
    end = max(pos + size for pos, _, size in spans)
    length = end - start
    if not length or old[src:src+length] != new[start:end]:
        raise ValueError('Icon block does not match the original player')
    return new[:start], new[end:], src, length


def digest(data):
    return sha256(data).hexdigest()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('archive', type=Path, help='Unmodified upstream v2.2.0-rc.1 Windows ZIP')
    cli.add_argument('--player', type=Path, default=ROOT/'build/Firefly')
    args = cli.parse_args()
    original = args.archive.read_bytes()
    if digest(original) != SOURCE:
        raise ValueError('Upstream ZIP checksum mismatch')
    with ZipFile(BytesIO(original)) as z:
        old = z.read('星轨伴行/AstralCompanion.exe')
    new = (args.player/'AstralCompanion.exe').read_bytes()
    js = (args.player/'web/ambient.js').read_bytes()
    # A stale V4.3 or V4.4 build can contain the very same ambient.js.
    product = f'2.2.0-rc.1+trusher.{VERSION}'
    if (product+'\0').encode('utf-16le') not in new:
        raise ValueError('Rebuild the player for '+product)
    if js != (ROOT/'web/ambient.js').read_bytes():
        raise ValueError('Rebuild the player after modifying ambient.js')
    prefix, suffix, src, size = split_player(old, new)
    out = ROOT/'build/windows-fix'
    out.mkdir(parents=True, exist_ok=True)
    fw = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319'
    notes = (HERE/'使用说明.txt').read_bytes()
    if f'windows-fix-v{VERSION}' not in notes.decode('utf-8'):
        raise ValueError('Update the release link in the installation notes')
    with TemporaryDirectory(dir=out) as scratch:
        temp = Path(scratch)
        (temp/'Data.cs').write_text(f'''internal static class Data {{
    internal const string Version = "{VERSION}";
    internal const int Offset = {src}, Count = {size};
    internal const string Original = "{SOURCE}", Exe = "{digest(new)}", JS = "{digest(js)}";
}}''', encoding='ascii')
        parts = {'before': prefix, 'after': suffix, 'script': js, 'notes': notes}
        for key, data in parts.items():
            (temp/key).write_bytes(data)
        subprocess.run([fw/'csc.exe', '/nologo', '/target:winexe', '/platform:x64', '/optimize+',
                        '/codepage:65001', '/out:ApplyFix.exe', '/r:System.Windows.Forms.dll',
                        '/r:System.IO.Compression.dll', '/r:System.IO.Compression.FileSystem.dll',
                        *[f'/resource:{k},{k}' for k in parts], 'Data.cs', HERE/'ApplyFix.cs'],
                       cwd=temp, check=True)
        package = out/(NAME+'.zip')
        with ZipFile(package, 'w', compression=ZIP_DEFLATED, compresslevel=9) as z:
            for item in (temp/'ApplyFix.exe', HERE/'使用说明.txt', ROOT/'LICENSE', ROOT/'ASSETS.md'):
                z.write(item, NAME+'/'+item.name)
    checksum = digest(package.read_bytes())+'  '+package.name+'\n'
    (out/'SHA256SUMS.txt').write_text(checksum, encoding='ascii', newline='\n')
    print(checksum, 'Player:', digest(new), '\nAmbient:', digest(js))


if __name__ == '__main__':
    main()
