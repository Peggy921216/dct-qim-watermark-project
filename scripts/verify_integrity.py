"""Check the packaged source/evidence files against SHA256SUMS."""
from pathlib import Path
import hashlib
ROOT=Path(__file__).resolve().parents[1]
failures=[];n=0
for line in (ROOT/'verification/SHA256SUMS.txt').read_text(encoding='utf-8').splitlines():
    expected,name=line.split('  ',1);p=ROOT/name;n+=1
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:failures.append(name)
print(f'Checked {n} packaged files; failures={len(failures)}')
for name in failures:print(name)
raise SystemExit(bool(failures))
