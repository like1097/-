"""主业务 API：反编译 manager.* 看请求构造 + 找 base URL + addCommonHeader"""
import re
from androguard.misc import AnalyzeAPK
from androguard.decompiler.decompiler import DecompilerDAD

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"
print("[*] Loading...", flush=True)
a, d, dx = AnalyzeAPK(APK)
print("[+] Loaded", flush=True)
dec = DecompilerDAD(d, dx)

def get_class(cn):
    cname = "L" + cn.replace(".", "/") + ";"
    for c in dx.get_classes():
        if c.name == cname: return c
    return None

def decomp(m):
    try: return dec.get_source_method(m)
    except Exception as e: return f"<err {e}>"

# 1. OkHttpManager 全部方法（含 addCommonHeader 和具体请求构造）
print("\n========== OkHttpManager 全反编译 ==========")
c = get_class("com.youloft.yftracker.helpers.OkHttpManager")
if c:
    cls = c.get_vm_class()
    for f in cls.get_fields():
        v = f.get_init_value()
        sv = getattr(v, "value", None) if v else None
        print(f"  field {f.name}:{f.get_descriptor()} = {sv!r}")
    for m in c.get_methods():
        meth = m.get_method()
        if meth.name in ("<clinit>", "<init>"):
            print(f"\n[[{meth.name}{meth.descriptor}]]")
            print(decomp(meth)[:2000])
        else:
            print(f"\n[[{meth.name}{meth.descriptor}]]")
            print(decomp(meth)[:2500])

# 2. com.youloft.watcher.manager.* 关键 manager 反编译 (找业务 base URL + sign)
print("\n========== com.youloft.watcher.manager.* 列表 ==========")
mgrs = []
for c in dx.get_classes():
    n = c.name.replace("/", ".").strip("L;")
    if n.startswith("com.youloft.watcher.manager."):
        mgrs.append(n)
mgrs = sorted(mgrs)
print(f"  total: {len(mgrs)}")
for n in mgrs:
    print("  ", n)

# 3. 反编译 r2 和 j3 (上面发现的 OkHttp.newCall 业务调用方)
for cn in ["com.youloft.watcher.manager.r2",
           "com.youloft.watcher.manager.j3",
           "com.youloft.watcher.manager.j3$e",
           "com.youloft.watcher.manager.SdkInitManager"]:
    print(f"\n========== {cn} ==========")
    c = get_class(cn)
    if not c:
        print("  NOT FOUND")
        continue
    cls = c.get_vm_class()
    for f in cls.get_fields():
        v = f.get_init_value()
        sv = getattr(v, "value", None) if v else None
        if sv: print(f"  field {f.name}:{f.get_descriptor()} = {sv!r}")
    for m in c.get_methods():
        meth = m.get_method()
        body = decomp(meth)
        # 只显示有 url/http/sign/aes/md5/api 关键词的方法
        if re.search(r"(http|api|sign|aes|md5|encrypt|Request|newCall|JSONObject|url)", body, re.I):
            print(f"\n[[{meth.name}{meth.descriptor}]]")
            print(body[:2500])

# 4. 找所有引用 EncryptUtils.aes128Encrypt 的方法
print("\n========== aes128Encrypt 的调用方 ==========")
c = get_class("com.youloft.yftracker.util.EncryptUtils")
if c:
    for m in c.get_methods():
        if m.get_method().name == "aes128Encrypt":
            for xc, xm, _ in m.get_xref_from():
                print(f"  {xc.name.replace('/','.').strip('L;')}::{xm.name}{xm.descriptor}")
            break

# 5. 列出 yftracker Constants 类 / Config 类的所有字符串字段
print("\n========== yftracker / watcher 常量类静态字段 ==========")
for cn in ["com.youloft.yftracker.Constant",
           "com.youloft.yftracker.asdk.ASDKConfig",
           "com.youloft.watcher.config.Constants",
           "com.youloft.watcher.config.Config",
           "com.youloft.config.SettingProvider"]:
    c = get_class(cn)
    if not c:
        # try fuzzy
        for cc in dx.get_classes():
            n = cc.name.replace("/", ".").strip("L;")
            if n.endswith("." + cn.split(".")[-1]) and (n.startswith("com.youloft") or n.startswith("com.byazt")):
                c = cc; break
    if not c:
        print(f"  {cn}: NOT FOUND")
        continue
    print(f"\n--- {c.name} ---")
    cls = c.get_vm_class()
    for f in cls.get_fields():
        v = f.get_init_value()
        sv = getattr(v, "value", None) if v else None
        if sv:
            print(f"  {f.name}:{f.get_descriptor()} = {sv!r}")
