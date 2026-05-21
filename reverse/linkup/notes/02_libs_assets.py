"""LinkUp APK - native .so 与 assets 详细分析
目标：识别业务 native (com.youloft.*) vs 三方 SDK；找疑似加密/签名 lib
"""
import os, zipfile, collections, json

APK = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\apk\linkup_1.5.5.apk"
OUT = r"C:\Users\Elevoc\.claude-ctf-workspace\reverse\linkup\notes\02_libs_assets.txt"

# 常见 SDK so 名映射（用于打标）
KNOWN_LIB_TAGS = {
    "libBaiduMapSDK": "百度地图",
    "libbdmap": "百度地图",
    "liblocSDK": "百度定位",
    "liblbs": "百度定位",
    "libtmsdk": "腾讯定位",
    "libloc": "定位通用",
    "libhmsmap": "华为地图",
    "libamap": "高德地图",
    "libgaode": "高德",
    "libBugly": "腾讯Bugly",
    "libxlog": "微信 xlog",
    "libtbs": "腾讯 X5",
    "libmsaoaidsec": "MSA OAID 安全",
    "libmsaoaid": "MSA OAID",
    "libsec-android": "网易/腾讯安全",
    "libsecurity": "安全",
    "libDataCloak": "数据脱敏",
    "libqrcode": "二维码",
    "libwxsdk": "微信SDK",
    "libwechatcommon": "微信",
    "libopenh264": "H264",
    "libffmpeg": "FFmpeg",
    "libavcodec": "FFmpeg",
    "libsoundtouch": "音频",
    "libyuv": "YUV",
    "libimage_processing_util": "图像处理",
    "libnative-lib": "通用 native",
    "libmmkv": "腾讯 MMKV",
    "libmsf": "腾讯 MSF",
    "libwcdb": "腾讯 WCDB",
    "libsqlite": "SQLite",
    "libgetuiext": "个推",
    "libpush": "推送",
    "libtt": "字节",
    "libpangle": "字节穿山甲",
    "libkwai": "快手",
    "libkwsgmain": "快手安全",
    "libcrashreport": "crash上报",
    "libumeng": "友盟",
    "libthinkingdata": "ThinkingData",
    "libreact": "React Native",
    "libhermes": "Hermes(RN)",
    "libflutter": "Flutter",
    "libapp.so": "Flutter app",
    "libsls": "阿里云SLS",
    "libnative-pag": "PAG动画",
    "libpag": "PAG",
    "libIjkSdl": "ijkplayer",
    "libijk": "ijkplayer",
    "libcap": "腾讯CAP",
    "libqnet": "腾讯网络",
    "libQNetworkOptimizer": "腾讯网络",
    "libv8": "V8 JS引擎",
    "libjsc": "JavaScriptCore",
    "libquickjs": "QuickJS",
    "libsign": "**疑似签名**",
    "libencrypt": "**疑似加密**",
    "libcrypto": "**OpenSSL/Crypto**",
    "libsodium": "**libsodium**",
    "libssl": "OpenSSL",
    "libmob": "Mob SDK",
    "libgo": "Golang 嵌入",
    "libyl": "**LinkUp 自研 (yl)**",
    "libyouloft": "**LinkUp 自研**",
    "libwatcher": "**LinkUp 自研**",
}

def tag(name):
    base = name.lower()
    hits = []
    for k, v in KNOWN_LIB_TAGS.items():
        if k.lower() in base:
            hits.append(v)
    return hits or ["(未知)"]

with zipfile.ZipFile(APK) as z:
    libs = [(n, z.getinfo(n).file_size) for n in z.namelist() if n.startswith("lib/")]
    assets = [(n, z.getinfo(n).file_size) for n in z.namelist() if n.startswith("assets/")]

# 按 abi 分组
by_abi = collections.defaultdict(list)
for n, s in libs:
    parts = n.split("/")
    if len(parts) >= 3:
        by_abi[parts[1]].append((parts[2], s))

with open(OUT, "w", encoding="utf-8") as f:
    f.write("=== Native libraries ===\n\n")
    # arm64-v8a 为主，列大小排序
    f.write("[arm64-v8a]  (size desc)\n")
    for name, size in sorted(by_abi.get("arm64-v8a", []), key=lambda x: -x[1]):
        tags = tag(name)
        f.write(f"  {size:>12,} B   {name:<45}  {','.join(tags)}\n")
    f.write("\n")

    # 业务相关 so（含 yl/watcher/youloft 等）
    f.write("\n=== 疑似业务/自研 .so ===\n")
    for name, size in sorted(by_abi.get("arm64-v8a", []), key=lambda x: -x[1]):
        if any(k in name.lower() for k in ["yl", "youloft", "watcher", "sign", "encrypt", "tprt", "naga", "shell"]):
            f.write(f"  {size:>12,} B   {name}\n")

    # assets 列表（>50KB 的）
    f.write("\n\n=== Assets (>= 20KB) ===\n")
    for name, size in sorted(assets, key=lambda x: -x[1]):
        if size >= 20*1024:
            f.write(f"  {size:>12,} B   {name}\n")

    # 完整 assets 列表
    f.write("\n\n=== All Assets ===\n")
    for name, size in sorted(assets):
        f.write(f"  {size:>10,} B   {name}\n")

print(f"Written {OUT}")
print(f"Total libs: {len(libs)}  assets: {len(assets)}")
