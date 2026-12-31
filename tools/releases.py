"""Check every release builds, copy them to the release names, and record their hashes.

The ROMs stay out of git; SHA256SUMS is committed so a tag build can prove it
reproduces them."""
from pathlib import Path
import hashlib,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
lines=[]
for build,name in [('build','Bacon Bit Bench (MBC5).gbc'),('build/mbc3','Bacon Bit Bench (MBC3).gbc'),('build/mbc5-sram128','Bacon Bit Bench (MBC5 128K SRAM).gbc'),('build/mbc3-2m','Bacon Bit Bench (MBC3 2 MiB ROM).gbc'),('build/mbc5-8m','Bacon Bit Bench (MBC5 8 MiB ROM).gbc')]:
 env=dict(os.environ,BB_BUILD_DIR=build)
 subprocess.run([sys.executable,'tools/check_build.py'],cwd=ROOT,env=env,check=True)
 source=ROOT/build/'bacon-bits.gbc';shutil.copyfile(source,ROOT/name)
 lines.append(hashlib.sha256(source.read_bytes()).hexdigest()+'  '+name)
(ROOT/'SHA256SUMS').write_text('\n'.join(lines)+'\n')
