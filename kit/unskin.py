"""unskin.py: switch off a skin pak (christmas snow, custom models) for recording, without breaking demo playback.
A demo only plays when every pak the server used is present with the same checksum. The checksum is built from the files' CRCs, not their names:
so the pak is rewritten with the same files in the same order under a prefix. It still passes the check, but overrides nothing.
usage: py unskin.py <pak.pk3>     (original kept next to it as <pak>.pk3.orig; copy it back to undo)"""
import zipfile, shutil, os, sys
src = sys.argv[1]; keep = src + '.orig'
if not os.path.exists(keep): shutil.copy2(src, keep)
zi = zipfile.ZipFile(keep); tmp = src + '.tmp'
with zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zo:
    for i in zi.infolist():
        if not i.is_dir(): zo.writestr('zz_off/' + i.filename, zi.read(i))
a = [i.CRC for i in zi.infolist() if i.file_size > 0]; b = [i.CRC for i in zipfile.ZipFile(tmp).infolist() if i.file_size > 0]
assert a == b, 'crc list changed'
os.replace(tmp, src); print('ok', os.path.basename(src), len(b), 'files switched off')
