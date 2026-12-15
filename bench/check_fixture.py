"""Known-answer probes for tools with incompatible summary formats."""
import json
import re
import subprocess
import tempfile
from pathlib import Path


def check_summary(argv, env, group):
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory)
        if group == 'xloc':
            (path / 'sample.c').write_text('// comment\n\nint value;\n')
        else:
            (path / 'one').write_bytes(bytes(range(256)) * 4096)
        output = subprocess.check_output(argv, cwd=directory, env=env, timeout=30,
                                         stderr=subprocess.PIPE, text=True)
    if group == 'xdu':
        if not re.search(r'(?<![\d.])(?:1(?:\.0+)?\s*MiB?|1\.05 MB|1024\s+\.)', output):
            raise ValueError('incorrect size for 1 MiB fixture')
        return '1 MiB'
    if 'json' in ' '.join(argv[1:]):
        result = json.loads(output)
        if isinstance(result, list):
            fields = result[0]
        else:
            fields = result.get('C') or result['languages'][0]
        counts = [int(v) for k, v in fields.items() if k.lower() in
                  ('blank', 'blanks', 'comment', 'comments', 'code')]
        ok = counts == [1, 1, 1]
    else:
        # Columns differ among tokei, scc and cloc. Each should report one C
        # file, one blank, one comment and one line of code.
        ok = re.search(r'^\s*C\s+1\s+(?:3\s+)?1\s+1\s+1(?:\s|$)', output, re.M)
    if not ok:
        raise ValueError('incorrect C fixture counts')
    return 'C: 1 code, 1 blank, 1 comment'
