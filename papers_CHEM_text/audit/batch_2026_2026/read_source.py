"""Print a source TXT with repeated extraction furniture removed for model review."""
import sys
from pathlib import Path

for stem in sys.argv[1:]:
    print('\nSOURCE:', stem)
    text = Path('papers_CHEM_text/audit/sources', stem + '.txt').read_text()
    for line in text.splitlines():
        s = ' '.join(line.split())
        if not s or any(v in s for v in [
            'PapaCambridge', 'papacambridge', 'Trace ID', 'Re-uploading',
            'Licensed for', '© Cambridge', 'Turn over', 'DO NOT WRITE IN THIS MARGIN',
        ]):
            continue
        if s.startswith('The Periodic Table of Elements') or s.startswith('NOTES FOR USE IN QUALITATIVE ANALYSIS'):
            break
        print(s)
