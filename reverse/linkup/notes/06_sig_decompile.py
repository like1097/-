"""反编译关键签名函数 + 找主业务网络入口"""
import re
from androguard.misc import AnalyzeAPK
from androguard.decompiler.decompiler import DecompilerDAD

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"
print("[*] Loading...", flush=True)
a, d, dx = AnalyzeAPK(APK)
print("[+] Loaded", flush=True)

dec = DecompilerDAD(d, dx)

def find_method(class_name_dotted, method_name, descriptor_prefix=""):
    cname = "L" + class_name_dotted.replace(".", "/") + ";"
    for c in dx.get_classes():
        if c.name != cname: continue
        for m in c.get_methods():
            meth = m.get_method()
            if meth.name != method_name: continue
            if descriptor_prefix and not meth.descriptor.startswith(descriptor_prefix):
                continue
            return c, m, meth
    return None, None, None

def decompile(meth):
    try:
        src = dec.get_source_method(meth)
        return src
    except Exception as e:
        return f"<decomp failed: {e}>"

# 1. signatureGet (OkHttpManager)
print("\n========== 1. com.youloft.yftracker.helpers.OkHttpManager.signatureGet ==========")
_, m, meth = find_method("com.youloft.yftracker.helpers.OkHttpManager", "signatureGet")
if meth:
    print(decompile(meth)[:5000])

# 2. com.zx.a.I8b7.z0.a(String,String,JSONObject)String
print("\n========== 2. com.zx.a.I8b7.z0.a(String,String,JSONObject) ==========")
_, m, meth = find_method("com.zx.a.I8b7.z0", "a", "(Ljava/lang/String; Ljava/lang/String; Lorg/json/JSONObject;)")
if meth:
    print(decompile(meth)[:5000])

# 3. ASDKManager.bindToken
print("\n========== 3. com.youloft.yftracker.asdk.ASDKManager.bindToken ==========")
_, m, meth = find_method("com.youloft.yftracker.asdk.ASDKManager", "bindToken")
if meth:
    print(decompile(meth)[:5000])

# 4. 搜索主业务网络层：扫 com.youloft.watcher.* 所有类找"http"/"api"
print("\n========== 4. com.youloft.watcher.* 中含 retrofit / okhttp / api / repo 的类 ==========")
keys = re.compile(r"(retrofit|okhttp|api|repo|net|http|service)", re.I)
hits = []
for c in dx.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if not name.startswith("com.youloft.watcher."): continue
    last = name.split(".")[-1]
    if keys.search(last):
        hits.append(name)
print(f"  total: {len(hits)}")
for n in sorted(hits)[:80]:
    print("  ", n)

# 5. 找 retrofit2 + okhttp3.OkHttpClient 的实例化点（看主入口）
print("\n========== 5. retrofit2.Retrofit$Builder / OkHttpClient$Builder 的业务调用方 ==========")
SEARCH = [
    ("retrofit2.Retrofit$Builder", "<init>"),
    ("okhttp3.OkHttpClient$Builder", "<init>"),
]
for cls_target, mtarget in SEARCH:
    cname = "L" + cls_target.replace(".", "/") + ";"
    for c in dx.get_classes():
        if c.name != cname: continue
        for m in c.get_methods():
            mname = m.get_method().name
            if mname != mtarget: continue
            for cls2, meth2, _ in m.get_xref_from():
                caller_cls = cls2.name.replace("/", ".").strip("L;")
                if caller_cls.startswith(("com.youloft", "com.byazt")):
                    print(f"  {cls_target}.{mtarget}  <-  {caller_cls}.{meth2.name}")
            break
