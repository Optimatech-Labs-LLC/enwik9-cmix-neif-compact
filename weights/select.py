from pathlib import Path
import json
selected=[]; rows=[]
for line in Path('costs').read_text().splitlines():
    ci,l,stock=map(int,line.split());b=(Path('picked')/f'{ci}-{l}').read_bytes()
    use=(len(b)+4<stock)
    if use:selected.append(f'{ci} {l}')
    rows.append(dict(family=ci,layer=l,stock=stock,candidate=len(b),rank=b[0],selected=use))
Path('selected').write_text('\n'.join(selected)+'\n')
Path('selection.json').write_text(json.dumps(rows,indent=1)+'\n')
print(len(selected),sum(r['stock']-r['candidate'] for r in rows if r['selected']))
