"""LinkUp APK 第一轮静态摸底
- AndroidManifest 关键字段
- 第三方 SDK 识别（按 package 前缀）
- dex/lib/assets 文件结构
- 是否多 dex / 是否加固
"""
import sys, json, zipfile, hashlib, re, collections, os

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"

# ---- 1. zip 层面 ----
with zipfile.ZipFile(APK) as z:
    names = z.namelist()
    sizes = {n: z.getinfo(n).file_size for n in names}

def has(prefix):
    return [n for n in names if n.startswith(prefix)]

dexes = sorted([n for n in names if re.match(r"^classes\d*\.dex$", n)])
libs = sorted([n for n in names if n.startswith("lib/")])
assets = sorted([n for n in names if n.startswith("assets/")])
metas = sorted([n for n in names if n.startswith("META-INF/")])

# ---- 2. apk 哈希 ----
with open(APK, "rb") as f:
    data = f.read()
sha256 = hashlib.sha256(data).hexdigest()

# ---- 3. abi + .so 列表 ----
abis = sorted({n.split("/")[1] for n in libs if "/" in n})
so_by_abi = collections.defaultdict(list)
for n in libs:
    parts = n.split("/")
    if len(parts) >= 3:
        so_by_abi[parts[1]].append((parts[2], sizes[n]))

# ---- 4. assets 看是否有加固/插件 ----
suspicious_assets = [n for n in assets if any(k in n.lower() for k in
    ["secneo", "stub", "tprt", "libshell", "libjiagu", "libtosprotection",
     "qihoo", "bangcle", "ijiami", "tencent_protect", "naga"])]

# ---- 5. 总报告 ----
report = {
    "apk_path": APK,
    "size_bytes": len(data),
    "sha256": sha256,
    "dex_count": len(dexes),
    "dex_files": [(d, sizes[d]) for d in dexes],
    "abis": abis,
    "so_count": len(libs),
    "so_by_abi_count": {a: len(v) for a, v in so_by_abi.items()},
    "assets_count": len(assets),
    "suspicious_assets": suspicious_assets,
    "meta_inf": metas[:30],
    "top_level_dirs": sorted({n.split("/")[0] for n in names if "/" in n}),
}

print(json.dumps(report, indent=2, ensure_ascii=False))

# ---- 6. AndroidManifest via androguard ----
print("\n=== AndroidManifest 分析 ===")
from androguard.core.apk import APK as AG_APK
apk = AG_APK(APK)

manifest = {
    "package": apk.get_package(),
    "version_name": apk.get_androidversion_name(),
    "version_code": apk.get_androidversion_code(),
    "min_sdk": apk.get_min_sdk_version(),
    "target_sdk": apk.get_target_sdk_version(),
    "main_activity": apk.get_main_activity(),
    "app_name": apk.get_app_name(),
    "permissions_count": len(apk.get_permissions()),
    "permissions": sorted(apk.get_permissions()),
    "activities_count": len(apk.get_activities()),
    "services_count": len(apk.get_services()),
    "receivers_count": len(apk.get_receivers()),
    "providers_count": len(apk.get_providers()),
    "is_signed_v1": apk.is_signed_v1(),
    "is_signed_v2": apk.is_signed_v2(),
    "is_signed_v3": apk.is_signed_v3() if hasattr(apk, 'is_signed_v3') else None,
    "signer_subject": [c.subject.human_friendly if hasattr(c, 'subject') else str(c)
                       for c in (apk.get_certificates() or [])][:3],
}
print(json.dumps(manifest, indent=2, ensure_ascii=False, default=str))

# ---- 7. 列出所有 Activity / Service / Receiver / Provider ----
print("\n=== Components ===")
for kind, items in [("activities", apk.get_activities()),
                    ("services", apk.get_services()),
                    ("receivers", apk.get_receivers()),
                    ("providers", apk.get_providers())]:
    print(f"\n[{kind}] {len(items)}")
    for x in items[:80]:
        print(" ", x)

# ---- 8. exported + intent-filter ----
print("\n=== Exported components with intent-filter ===")
for typ in ("activity", "service", "receiver", "provider"):
    for el in apk.get_android_manifest_xml().findall(".//" + typ):
        name = el.get("{http://schemas.android.com/apk/res/android}name")
        exported = el.get("{http://schemas.android.com/apk/res/android}exported")
        if_ = el.findall(".//intent-filter")
        if exported == "true" or if_:
            schemes = []
            for f in if_:
                for d in f.findall("data"):
                    s = d.get("{http://schemas.android.com/apk/res/android}scheme")
                    h = d.get("{http://schemas.android.com/apk/res/android}host")
                    if s: schemes.append((s, h))
            print(f"  [{typ}] {name} exported={exported} schemes={schemes}")
