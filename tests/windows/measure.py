"""Compare V4.4 and the working tree on a synthetic Windows x64 WebView2 page.

Use Python 3.10+ in a trusted full Git clone of Trusher/astral-companion.
A source ZIP lacks the baseline history. Build the player first and use
python -B tests/windows/measure.py --player build/Firefly
The fixture uses local SDK files and a temporary WebView profile. It measures
panel detection, excluding the real ChatGPT client and final overlay paint.
"""
import argparse
import os
from pathlib import Path
import re
import shutil
from statistics import median
import subprocess
import sys
import tempfile
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = 'src/windows/Geometry.cs'
BASELINE = '52b08d76c936261fee8e37462c29ff5703fd9a99'
COMPONENTS = ('Microsoft.Web.WebView2.Core.dll', 'Microsoft.Web.WebView2.WinForms.dll',
              'WebView2Loader.dll')


def run_case(folder, label, geometry, current):
    framework = Path(os.environ['WINDIR']) / 'Microsoft.NET/Framework64/v4.0.30319'
    refs = ['System.Drawing.dll', 'System.Windows.Forms.dll', *COMPONENTS[:2]]
    refs.extend(str(framework / 'WPF' / name) for name in
                ('UIAutomationClient.dll', 'UIAutomationTypes.dll', 'WindowsBase.dll'))
    exe = folder / (label + '.exe')
    options = ['/define:V45'] if current else []
    subprocess.run([framework / 'csc.exe', '/nologo', '/target:exe', '/platform:x64',
                    '/optimize+', '/codepage:65001', '/out:' + exe.name, *options,
                    *['/r:' + ref for ref in refs], HERE / 'PanelSwitch.cs', geometry],
                   cwd=folder, check=True)
    print(f'Running {label}', flush=True)
    process = subprocess.run([exe], cwd=folder, stdout=subprocess.PIPE, timeout=60,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    output = process.stdout.decode('ascii', errors='replace')
    if process.returncode or not output.rstrip().endswith('PASS'):
        raise RuntimeError(f'{label} failed (exit {process.returncode})\n{output}')
    for direction in ('shrink', 'expand'):
        values = [int(m) for m in re.findall(rf'^{direction} (\d+) ms ', output, re.MULTILINE)]
        if len(values) != 8:
            raise RuntimeError(f'{label} expected eight {direction} samples\n{output}')
        print(f'{label} {direction}  n=8  median {median(values):g} ms  '
              f'range {min(values)}-{max(values)} ms')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--player', type=Path, default=ROOT / 'build/Firefly',
                     help='Built Windows player folder with the WebView2 DLLs')
    args = cli.parse_args()
    if os.name != 'nt' or sys.version_info < (3, 10):
        cli.error('Run on Windows x64 with Python 3.10 or newer.')
    if not (ROOT / '.git').exists():
        cli.error('Use a trusted full Git clone of Trusher/astral-companion, not a source ZIP.')
    baseline = subprocess.check_output(['git', 'show', BASELINE + ':' + SOURCE], cwd=ROOT,
                                       env=dict(os.environ, GIT_NO_LAZY_FETCH='1',
                                                GIT_NO_REPLACE_OBJECTS='1'))
    temp = tempfile.TemporaryDirectory(prefix='astral-panel-')
    folder = Path(temp.name)
    try:
        for name in COMPONENTS:
            shutil.copyfile(args.player / name, folder / name)
        previous = folder / 'Geometry44.cs'
        previous.write_bytes(baseline)
        run_case(folder, 'V4.4', previous, False)
        run_case(folder, 'V4.5', ROOT / SOURCE, True)
    finally:
        # WebView2 can release profile files shortly after the form closes.
        for attempt in range(20):
            try:
                temp.cleanup()
                break
            except OSError:
                if attempt == 19:
                    raise
                time.sleep(0.25)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f'Panel timing failed. {exc}')
