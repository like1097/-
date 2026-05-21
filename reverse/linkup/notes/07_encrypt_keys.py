"""挖 AES 密钥 + 主业务网络层"""
import re
from androguard.misc import AnalyzeAPK
from androguard.decompiler.decompiler import DecompilerDAD

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"
print("[*] Loading...", flush=True)
a, d, dx = AnalyzeAPK(APK)
print("[+] Loaded", flush=True)
dec = DecompilerDAD(d, dx)

def get_class(cname_dotted):
    cname = "L" + cname_dotted.replace(".", "/") + ";"
    for c in dx.get_classes():
        if c.name == cname:
            return c
    return None

def decompile_method(meth):
    try:
        return dec.get_source_method(meth)
    except Exception as e:
        return f"<err {e}>"

# 1) com.youloft.yftracker.util.EncryptUtils 全反编译
print("\n========== EncryptUtils 全类反编译 ==========")
c = get_class("com.youloft.yftracker.util.EncryptUtils")
if c:
    # 静态字段（可能藏 KEY）
    print("--- Static fields ---")
    cls = c.get_vm_class()
    for f in cls.get_fields():
        v = f.get_init_value()
        sv = getattr(v, "value", None) if v else None
        print(f"  {f.name}:{f.get_descriptor()}  = {sv!r}")
    print("\n--- Methods (decompile) ---")
    for m in c.get_methods():
        meth = m.get_method()
        if meth.name in ("<clinit>", "<init>"):
            print(f"\n[[{meth.name}]]")
            print(decompile_method(meth)[:2000])
        elif "aes" in meth.name.lower() or "md5" in meth.name.lower() or "encrypt" in meth.name.lower() or "decrypt" in meth.name.lower() or "key" in meth.name.lower():
            print(f"\n[[{meth.name}{meth.descriptor}]]")
            print(decompile_method(meth)[:2000])
else:
    print("  NOT FOUND")

# 2) 用 signatureGet 的调用方
print("\n========== signatureGet 的调用方 ==========")
c = get_class("com.youloft.yftracker.helpers.OkHttpManager")
if c:
    for m in c.get_methods():
        if m.get_method().name == "signatureGet":
            for xc, xm, _ in m.get_xref_from():
                cn = xc.name.replace("/", ".").strip("L;")
                print(f"  caller: {cn}::{xm.name}{xm.descriptor}")

# 3) OkHttpManager 完整反编译（看请求构造）
print("\n========== OkHttpManager 关键方法反编译 ==========")
c = get_class("com.youloft.yftracker.helpers.OkHttpManager")
if c:
    cls = c.get_vm_class()
    for f in cls.get_fields():
        v = f.get_init_value()
        sv = getattr(v, "value", None) if v else None
        if sv: print(f"  field {f.name}: {sv!r}")
    for m in c.get_methods():
        meth = m.get_method()
        mn = meth.name
        if mn in ("doGet", "doPost", "doRequest", "get", "post", "request", "buildRequest", "buildUrl", "execute"):
            print(f"\n[[{mn}{meth.descriptor}]]")
            print(decompile_method(meth)[:3500])

# 4) 列出 com.youloft.* 下"非 yftracker"的所有 Retrofit/HTTP 关键字
print("\n========== com.youloft.watcher.* 主业务网络层候选 ==========")
hits = []
for c in dx.get_classes():
    n = c.name.replace("/", ".").strip("L;")
    if not n.startswith("com.youloft.watcher."): continue
    if n.startswith("com.youloft.yftracker"): continue
    last = n.split(".")[-1].lower()
    if any(k in last for k in ("repo", "api", "net", "request", "client", "service", "okhttp", "retrofit", "data")):
        hits.append(n)
for n in sorted(hits)[:60]:
    print("  ", n)

# 5) 找 retrofit2.Retrofit$Builder.<init> 的所有 caller (不局限业务)
print("\n========== retrofit2.Retrofit$Builder.<init> 的所有调用方 ==========")
for c in dx.get_classes():
    if c.name != "Lretrofit2/Retrofit$Builder;": continue
    for m in c.get_methods():
        if m.get_method().name != "<init>": continue
        for xc, xm, _ in m.get_xref_from():
            cn = xc.name.replace("/", ".").strip("L;")
            print(f"  {cn}::{xm.name}")

# 6) 找 OkHttpClient.newCall 调用方
print("\n========== okhttp3.OkHttpClient.newCall 调用方（业务过滤）==========")
for c in dx.get_classes():
    if c.name != "Lokhttp3/OkHttpClient;": continue
    for m in c.get_methods():
        if m.get_method().name != "newCall": continue
        callers = set()
        for xc, xm, _ in m.get_xref_from():
            cn = xc.name.replace("/", ".").strip("L;")
            if cn.startswith(("com.youloft", "com.byazt", "com.smartdigimkt")):
                callers.add(cn)
        for cn in sorted(callers)[:40]:
            print(f"  {cn}")
