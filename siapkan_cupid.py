import glob, os, re, shutil, zipfile

shutil.rmtree('/tmp/c', ignore_errors=True)
zipfile.ZipFile('cupid_bin.zip').extractall('/tmp/c')
shutil.copytree('Binaries/ingres', 'Binaries/cupid', dirs_exist_ok=True)

PETA = {
    'ChipInfoDxe': 'ChipInfo',
    'DALSYSDxe': 'DALSys',
    'GLinkDxe': 'GlinkDxe',
    'HALIOMMUDxe': 'HALIOMMU',
    'HWIODxe': 'HWIODxeDriver',
    'I2CDxe': 'I2C',
    'PlatformInfoDxe': 'PlatformInfoDxeDriver',
    'SPIDxe': 'SPI',
    'SPMIDxe': 'SPMI',
    'TLMMDxe': 'DALTLMM',
    'XhciPciEmulationDxe': 'XhciPciEmulation',
}

def baca(p):
    with open(p, 'rb') as f:
        return f.read()

def tulis(p, data):
    with open(p, 'wb') as f:
        f.write(data)

def tambal(asli, patched, target):
    """Pindahkan perubahan patch ingres ke driver cupid."""
    if len(asli) != len(patched):
        return None
    grup = []
    for i in (i for i in range(len(asli)) if asli[i] != patched[i]):
        if grup and i - grup[-1][1] < 8:
            grup[-1][1] = i + 1
        else:
            grup.append([i, i + 1])
    hasil = bytearray(target)
    for s, e in grup:
        for c in (32, 16, 8, 4):
            a = max(s - c, 0)
            pola = asli[a:e + c]
            pos = target.find(pola)
            if pos >= 0 and target.find(pola, pos + 1) < 0:
                x = pos + s - a
                hasil[x:x + e - s] = patched[s:e]
                break
        else:
            return None
    return bytes(hasil)

for inf in sorted(glob.glob('Binaries/cupid/QcomPkg/**/*.inf', recursive=True)):
    teks = open(inf).read()
    m = re.search(r'PE32\|([^|\s]+)', teks)
    if not m:
        continue
    folder = os.path.dirname(inf)
    nama = os.path.basename(inf)[:-4]
    hp = None
    kandidat = [nama, re.sub(r'(La|LA)$', '', nama)]
    if nama in PETA:
        kandidat.insert(0, PETA[nama])
    for n in kandidat:
        if os.path.exists(f'/tmp/c/Drivers/{n}/{n}.efi'):
            hp = f'/tmp/c/Drivers/{n}/{n}'
            break
    if not hp:
        print('PAKAI INGRES', nama)
        continue
    pe = os.path.join(folder, m[1])
    baru = baca(hp + '.efi')
    if '.patched' in m[1]:
        asli = baca(pe.replace('.patched', ''))
        if baru != asli:
            baru = tambal(asli, baca(pe), baru)
            print('PATCH OK' if baru else 'PATCH GAGAL (pakai ingres)', nama)
        else:
            baru = None
    if baru:
        tulis(pe, baru)
    d = re.search(r'DEPEX\|([^|\s]+)', teks)
    if d and os.path.exists(hp + '.depex') and '.patched' not in m[1]:
        shutil.copy(hp + '.depex', os.path.join(folder, d[1]))

for f in os.listdir('Binaries/cupid/RawFiles'):
    src = '/tmp/c/RawFiles/' + f
    if os.path.exists(src):
        shutil.copy(src, 'Binaries/cupid/RawFiles/' + f)
    else:
        print('RAW PAKAI INGRES', f)

pil_cfg = os.path.join('Binaries', 'cupid', 'RawFiles', 'uefipil.cfg')
if os.path.isfile(pil_cfg):
    txt = open(pil_cfg, 'r', encoding='utf-8', errors='ignore').read()
    m_auto = re.search(r'(\[AUTO\]\s*\r?\n\s*ABL\s*\r?\n)', txt)
    if m_auto and 'FULL_ADSP' not in txt.split('[AUTO]', 1)[1].split('[', 1)[0]:
        txt = txt.replace(m_auto.group(1), m_auto.group(1) + 'FULL_ADSP\n', 1)
        with open(pil_cfg, 'w', encoding='utf-8') as f:
            f.write(txt)
        print('PATCH OK uefipil.cfg (AUTO FULL_ADSP)')
    else:
        print('SKIP uefipil.cfg (FULL_ADSP sudah ada atau blok AUTO tidak cocok)')

for p in glob.glob('Platforms/Xiaomi/cupidPkg/**/*', recursive=True):
    if os.path.isfile(p):
        tulis(p, baca(p).replace(b'Binaries/ingres/', b'Binaries/cupid/'))
print('Selesai')
