"""第二轮网络分析：修复 androguard API
- 抽业务 URL
- 列业务网络相关类
- 反编译 com.zx z0.a 签名候选
"""
import re
from androguard.misc import AnalyzeAPK

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"

print("[*] Loading APK ...", flush=True)
a, d, dx = AnalyzeAPK(APK)
print("[+] Loaded", flush=True)

# 1) 业务 URL（修正 API：dx.strings 是 dict）
print("\n=== 业务包字符串中的 URL ===")
biz_prefix = ("com.youloft", "com.byazt", "com.smartdigimkt")
exclude_hosts = ("googleapis", ".qq.com", "umeng.com", "tencent", "bytedance", "snssdk", "baidu",
                 "huawei", "xiaomi.com", "vivo.com", "oppo.com", "honor.com", "anythinkcdn",
                 "amap.com", "alipay.com", "alibaba", "ksapisrv.com", "tttick.com")
url_re = re.compile(r"^https?://[^\s\"<>{}]+")

found = []
# dx.strings 是 {string: StringAnalysis}
for s_val, s_obj in dx.strings.items():
    if not isinstance(s_val, str) or not url_re.match(s_val):
        continue
    if any(h in s_val for h in exclude_hosts):
        continue
    # 看是谁引用
    refs = list(s_obj.get_xref_from())
    for cls, mth in refs:
        cname = cls.name.replace("/", ".").strip("L;") if hasattr(cls, "name") else str(cls)
        if cname.startswith(biz_prefix):
            found.append((cname, s_val))
            break

# 去重 + 排序
uniq = sorted(set(found), key=lambda x: x[1])
print(f"  total: {len(uniq)}")
for c, u in uniq[:120]:
    print(f"  [{c}]")
    print(f"    {u}")

# 2) 业务包中含"sign/token/aes/encrypt/base64"的方法
print("\n=== 业务包中加密/签名相关方法（按方法名匹配） ===")
pat = re.compile(r"sign|token|aes|md5|sha\d|hmac|encrypt|decrypt|cipher|base64|secret|appkey", re.I)
cnt = 0
for c in dx.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if not name.startswith(biz_prefix):
        continue
    for m in c.get_methods():
        mname = m.get_method().name
        if pat.search(mname):
            print(f"  {name}::{mname}{m.get_method().descriptor}")
            cnt += 1
            if cnt > 80:
                break
    if cnt > 80:
        break

# 3) 业务包里出现的 base URL 常量字段
print("\n=== 业务包静态字段中的 URL/Host ===")
url_hosts = set()
for c in dx.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if not name.startswith(biz_prefix):
        continue
    cls = c.get_vm_class()
    for f in cls.get_fields():
        v = f.get_init_value()
        if v is None: continue
        sv = getattr(v, "value", None)
        if not isinstance(sv, str): continue
        if "http" in sv or ".com" in sv or ".cn" in sv or ".net" in sv:
            url_hosts.add((name, f.name, sv))

for n, fn, sv in sorted(url_hosts)[:60]:
    print(f"  {n}.{fn} = {sv}")

# 4) 列 com.youloft.watcher.* 子包统计
print("\n=== com.youloft.watcher.* 子包统计 ===")
from collections import Counter
ctr = Counter()
for c in dx.get_classes():
    name = c.name.replace("/", ".").strip("L;")
    if name.startswith("com.youloft.watcher."):
        sub = ".".join(name.split(".")[:5])
        ctr[sub] += 1
for k, v in ctr.most_common(30):
    print(f"  {v:>4}  {k}")
