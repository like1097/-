"""聚焦 LinkUp 业务网络层：
- 找 OkHttp Interceptor
- 找业务包 com.youloft.watcher.* 的网络相关类
- 抽取 base URL / api endpoint 字符串
- 反编译关键签名方法
"""
import os, re, json
from androguard.misc import AnalyzeAPK
from androguard.decompiler import decompiler

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"

print("[*] Loading APK ...", flush=True)
a, d, dx = AnalyzeAPK(APK)
print("[+] Loaded", flush=True)

# === 1. 列出所有 OkHttp Interceptor 实现 ===
print("\n=== OkHttp Interceptor 实现类（业务/自研） ===")
INTERCEPTOR_SIG = "Lokhttp3/Interceptor;"
impl_classes = []
for c in dx.get_classes():
    cls = c.get_vm_class()
    if not cls:
        continue
    try:
        interfaces = cls.get_interfaces()
    except Exception:
        interfaces = []
    if not interfaces:
        continue
    if any(INTERCEPTOR_SIG in (i if isinstance(i, str) else i.get_type() if hasattr(i,'get_type') else str(i)) for i in interfaces):
        name = c.name.replace("/", ".").strip("L;")
        impl_classes.append(name)

# 业务 vs 三方
biz = [n for n in impl_classes if n.startswith(("com.youloft", "com.byazt", "com.smartdigimkt", "com.zx"))]
third = [n for n in impl_classes if n not in biz]
print(f"  total = {len(impl_classes)}")
print(f"  [业务/自研] {len(biz)}:")
for n in sorted(biz):
    print("    ", n)
print(f"  [第三方 SDK] {len(third)} (省略，仅打印前 25):")
for n in sorted(third)[:25]:
    print("    ", n)

# === 2. 抽取业务包里所有 http/https 字符串 ===
print("\n=== com.youloft.* / com.byazt.* 中出现的 URL ===")
url_set = set()
for s in dx.get_strings_analysis():
    sv = s.get_value()
    if not isinstance(sv, str): continue
    if not (sv.startswith("http://") or sv.startswith("https://")): continue
    # 排除明显三方
    skip = ("googleapis", "qq.com", "tencent", "umeng", "bytedance", "baidu", "huawei", "xiaomi",
            "vivo", "oppo", "honor", "anythinkcdn", "anythinktech", "amap", "kwai", "schemastore",
            "w3.org", "apache.org", "openssl", "github.com", "tttick.com")
    for src_cls in s.get_xref_from():
        cname = src_cls[0].name.replace("/",".").strip("L;") if hasattr(src_cls[0], 'name') else str(src_cls[0])
        if cname.startswith(("com.youloft", "com.byazt")):
            url_set.add((cname.split(".",4)[:4] and ".".join(cname.split(".",4)[:4]) or cname, sv))
            break

urls_only = sorted({u for _, u in url_set})
print(f"  total: {len(urls_only)}")
for u in urls_only[:80]:
    print("  ", u)

# === 3. com.youloft.watcher.* 关键业务类 ===
print("\n=== com.youloft.watcher.* 关键业务类（按命名筛选） ===")
key_words = re.compile(r"(Application|Splash|Network|Api|Http|OkHttp|Sign|Token|Encrypt|Crypto|Auth|Login|Interceptor|Repo|Service|Request|Response|Header)\b", re.I)
hits = []
for c in dx.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if name.startswith("com.youloft."):
        if key_words.search(name.split(".")[-1]):
            hits.append(name)
print(f"  total: {len(hits)}")
for n in sorted(hits):
    print("  ", n)

# === 4. 反编译 ZX SDK 关键签名函数 z0.a(String, String, JSONObject) ===
print("\n=== 反编译 com.zx.a.I8b7.z0.a(String,String,JSONObject)String  (核心签名候选) ===")
try:
    target = next(c for c in dx.get_classes() if c.name == "Lcom/zx/a/I8b7/z0;")
    for m in target.get_methods():
        meth = m.get_method()
        if meth.name == "a" and meth.descriptor.startswith("(Ljava/lang/String; Ljava/lang/String; Lorg/json/JSONObject;)"):
            print("  Found method:", meth.name + meth.descriptor)
            src = m.source() if hasattr(m, 'source') else None
            if src:
                print(src[:3000])
            else:
                # fallback: decompile w/ DAD
                from androguard.decompiler.decompiler import DecompilerDAD
                dec = DecompilerDAD(d, dx)
                print(dec.get_source_method(meth)[:3000])
            break
except Exception as e:
    print("  decompile failed:", e)

# === 5. 业务初始化入口：列出 com.youloft 顶级目录 ===
print("\n=== com.youloft 顶级目录树（深度 4） ===")
tree = {}
for c in dx.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if name.startswith("com.youloft."):
        parts = name.split(".")
        cur = tree
        for p in parts[:5]:
            cur = cur.setdefault(p, {})

def emit(t, indent=0, max_kids=10):
    keys = sorted(t.keys())
    for k in keys[:max_kids]:
        sub = t[k]
        print("  "*indent + ("+ " if sub else "- ") + k)
        emit(sub, indent+1, max_kids=20 if indent < 2 else 6)
    if len(keys) > max_kids:
        print("  "*indent + f"... (+{len(keys)-max_kids} more)")

emit(tree)
