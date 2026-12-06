"""Pack two decoder prefixes using the upstream stub, transform, warm-up, and exact cutoff."""
import os,re,shlex,struct,subprocess
from pathlib import Path
lab=Path.cwd(); toolsrc=lab/'src/tools_src/packer'
script=(toolsrc/'build_packer.sh').read_text()
defs=script[script.index('S2BASE='):script.index('  local len fend')]
defs=defs.replace('gcc $CFL2','x86_64-linux-gnu-gcc $CFL2')
subprocess.run(['bash','-ec','SRC="$1"; OBJCOPY_SS=x86_64-linux-gnu-objcopy\n'+defs+'\n}\nbuild_stub cutstub ""','-',str(toolsrc)],check=True)
syms=subprocess.check_output(['x86_64-linux-gnu-nm','cutstub.s2.elf'],text=True)
textlen=int(re.search(r'^(\w+) . s2_textend$',syms,re.M)[1],16)-0x10000000
comp=Path('prep/comp9').read_bytes()
stub_len=struct.unpack_from('<I',comp,120)[0]
Path('cutstub.ss').write_bytes(comp[:stub_len])
run=lambda *a:subprocess.run(list(map(str,a)),check=True)
run('./pack-eval','boot','cutstub.s2.bin','cutstub.warm.cm')
assert Path('cutstub.warm.cm').read_bytes() in Path('cutstub.ss').read_bytes()
# Fresh processes are necessary, as the CM model carries state.
for arm in ('on',):
 name='ship-'+arm; ss=name+'.ss'
 run('./strip-sections',name,ss)
 segments=subprocess.check_output(['readelf','-lW',ss],text=True).splitlines()
 nd=int([l.split()[1] for l in segments if l.strip().startswith('LOAD ') and int(l.split()[4],16)][-1],16)
 run('./pack-eval','xform',ss,name+'.xf')
 warm=['cutstub.s2.bin',textlen]
 run('./pack-eval','compress',name+'.xf',name+'.cm',*warm)
 run('./pack-eval','pack','cutstub.ss',name+'.cm',Path(ss).stat().st_size,nd,name+'.full',*warm)
 run('./pack-eval','cut',name+'.full',name+'.dec')
 run('./pack-eval','unpack',name+'.dec',name+'.check',*warm)
 assert Path(name+'.check').read_bytes()[:nd]==Path(ss).read_bytes()[:nd]
 print(arm,'decoder',Path(name+'.dec').stat().st_size,flush=True)
