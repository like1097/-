"""ELF 静态分析：列出关键 .so 的导出 / 导入 / 字符串特征"""
import os, sys, re
from elftools.elf.elffile import ELFFile
from elftools.elf.dynamic import DynamicSection
from elftools.elf.sections import SymbolTableSection

LIB_DIR = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\extract\lib\arm64-v8a"
TARGETS = [
    "libtobEmbedEncrypt.so", "libzxprotect.so", "libsgcore.so",
    "libcipherdb.so", "libturingad.so", "libn.so", "libtiny_magic.so",
    "libhyphenate.so", "libpanglearmor.so", "libumeng-spy.so",
]

def analyze(path):
    with open(path, "rb") as f:
        elf = ELFFile(f)
        exports = []
        imports = []
        for sect in elf.iter_sections():
            if isinstance(sect, SymbolTableSection):
                for sym in sect.iter_symbols():
                    name = sym.name
                    if not name: continue
                    if sym['st_info']['bind'] == 'STB_GLOBAL' and sym['st_shndx'] != 'SHN_UNDEF':
                        exports.append((name, sym['st_size']))
                    elif sym['st_shndx'] == 'SHN_UNDEF':
                        imports.append(name)
            if isinstance(sect, DynamicSection):
                pass
        dyn_libs = []
        for sect in elf.iter_sections():
            if isinstance(sect, DynamicSection):
                for tag in sect.iter_tags():
                    if tag.entry.d_tag == 'DT_NEEDED':
                        dyn_libs.append(tag.needed)

    return {"path": os.path.basename(path),
            "exports": exports,
            "imports": imports,
            "needed": dyn_libs}

def short(symbols, n=30, pat=None):
    out = []
    for s in symbols:
        if pat and not re.search(pat, s if isinstance(s, str) else s[0], re.I):
            continue
        out.append(s)
        if len(out) >= n: break
    return out

PATTERNS = {
    "JNI": r"^(Java_|JNI_)",
    "Crypto": r"AES|HMAC|SHA\d|MD5|RSA|EC|Sign|Sm[234]|Encrypt|Decrypt|Crypt|Cipher",
    "OpenSSL": r"^(EVP_|RSA_|AES_|SHA\d?_|HMAC_|BIO_|EC_|X509)",
    "JNI_Reg": r"RegisterNatives|GetEnv|FindClass|GetMethodID|JNIEnv",
}

for f in TARGETS:
    p = os.path.join(LIB_DIR, f)
    if not os.path.exists(p):
        print(f"-- {f}: missing"); continue
    info = analyze(p)
    print(f"\n========== {info['path']} ==========")
    print(f"NEEDED: {', '.join(info['needed'])}")
    print(f"Exports total: {len(info['exports'])}")
    # JNI exports
    jni = [(n, s) for n, s in info['exports'] if re.match(r"^(Java_|JNI_)", n)]
    print(f"JNI exports: {len(jni)}")
    for n, s in jni[:25]:
        print(f"  + {n}  [{s}B]")
    # 顶级导出（按 size desc）
    top = sorted(info['exports'], key=lambda x: -x[1])[:15]
    print("Top-15 exports (by code size):")
    for n, s in top:
        print(f"  * {s:>7}B  {n}")
    # 关键导入
    print("Notable imports:")
    for cat, pat in PATTERNS.items():
        hits = [i for i in info['imports'] if re.search(pat, i, re.I)]
        if hits:
            print(f"  [{cat}] {', '.join(hits[:15])}")
