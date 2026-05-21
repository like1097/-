"""用 androguard 在 Smali 层面查看 com.zx.a.I8b7.* 与调用方
不依赖 jadx，能立刻分析关键加密层。
"""
import os, re, sys, json
from androguard.misc import AnalyzeAPK
from androguard.core import dex as dx

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"
OUT_DIR = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\notes"

print("[*] Loading APK (may take a minute)...", flush=True)
a, d, dx_obj = AnalyzeAPK(APK)
print(f"[+] Loaded. {len(d)} dex objects", flush=True)

# 1) 列 com.zx.a.* 下的所有类
zx_classes = []
for c in dx_obj.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if name.startswith("com.zx.a"):
        zx_classes.append(c)

print(f"\n=== com.zx.a.* 类共 {len(zx_classes)} 个 ===")
for c in zx_classes[:40]:
    print(f"  {c.name}  methods={len(list(c.get_methods()))}  fields={len(list(c.get_fields()))}")

# 2) 列每个类的 native 方法
print("\n=== Native methods in com.zx.a.* ===")
for c in zx_classes:
    for m in c.get_methods():
        meth = m.get_method()
        if meth.get_access_flags() & 0x100:  # ACC_NATIVE
            print(f"  {c.name}::{meth.name}{meth.descriptor}  access={hex(meth.get_access_flags())}")

# 3) 谁调用了 com.zx.a.* （xref）
print("\n=== Callers of com.zx.a.* (xref) ===")
callers = {}  # caller_class -> set of callee
for c in zx_classes:
    for m in c.get_methods():
        for _, caller, _ in m.get_xref_from():
            cname = caller.class_name.replace("/", ".").strip("L;")
            mname = caller.name
            if cname.startswith("com.zx.a"): continue
            callers.setdefault(cname, set()).add(f"{c.name.split('/')[-1].strip(';')}::{m.name}")

callers_sorted = sorted(callers.items(), key=lambda x: -len(x[1]))[:30]
for k, v in callers_sorted:
    print(f"  {k:<70}  -> {len(v)} 处")

# 4) 寻找 OkHttp Interceptor
print("\n=== okhttp3 / Interceptor 相关类 (业务前缀) ===")
candidates = []
for c in dx_obj.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if "interceptor" in name.lower() or name.endswith(".Interceptor"):
        candidates.append(name)
print(f"  count={len(candidates)}; sample:")
for n in candidates[:40]:
    print("  ", n)

# 5) com.youloft.watcher.* 关键业务类（Application / Splash / 网络）
print("\n=== com.youloft.watcher.* 关键类 ===")
yl_classes = []
for c in dx_obj.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if name.startswith("com.youloft"):
        yl_classes.append(name)
print(f"  total com.youloft.* classes: {len(yl_classes)}")
for n in sorted(yl_classes):
    if re.search(r"(Application|Splash|Network|Api|Http|Sign|Token|Encrypt|Crypto|Auth|Login)\b", n.split(".")[-1], re.I):
        print("  ", n)

# 6) 列出与 Network/Http 有关的注解配置（OkHttp 版本指纹）
print("\n=== OkHttp top-level files ===")
import zipfile
with zipfile.ZipFile(APK) as z:
    for n in z.namelist():
        if n.startswith("okhttp3/") and not n.endswith("/"):
            print("  ", n)
