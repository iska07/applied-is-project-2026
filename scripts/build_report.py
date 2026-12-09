"""Build the editable report and export the same document to PDF with LibreOffice."""
from pathlib import Path
import argparse
import runpy
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--libreoffice', help='Path to soffice executable')
    args = parser.parse_args()
    runpy.run_path(str(ROOT / 'scripts/build_submission.py'), run_name='__main__')
    office = args.libreoffice or shutil.which('soffice')
    if not office:
        print('DOCX created. Install LibreOffice or pass --libreoffice to export PDF.')
        return
    output = ROOT / 'output/pdf'
    output.mkdir(parents=True, exist_ok=True)
    source = ROOT / 'output/docx/FORMA_report_Zhalgasov_IS24A1.docx'
    with tempfile.TemporaryDirectory(prefix='forma-office-') as profile:
        subprocess.run([office, '--headless', '-env:UserInstallation=' + Path(profile).as_uri(),
                        '--convert-to', 'pdf', '--outdir', str(output), str(source)],
                       check=True, timeout=120)
    print(output / (source.stem + '.pdf'))

if __name__ == '__main__':
    main()
