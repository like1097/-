import sqlite3, json, time

DB = r"D:\Codex\new-api\data\one-api.db"
KEYS_FILE = r"C:\Users\Elevoc\AppData\Local\Temp\hhhl_keys2_clean.txt"

with open(KEYS_FILE, "r", encoding="utf-8") as f:
    keys = [ln.strip() for ln in f if ln.strip().startswith("sk-")]

print(f"loaded {len(keys)} keys")
key_blob = "\n".join(keys)

models = [
    "gpt-5", "gpt-5.1", "gpt-5.2", "gpt-5.3-codex", "gpt-5.3-codex-spark",
    "gpt-5.4", "gpt-5.4-mini", "gpt-5.5", "gpt-5-codex", "gpt-5-codex-mini",
    "gpt-5.1-codex", "gpt-5.1-codex-mini", "gpt-5.1-codex-max", "gpt-5.2-codex",
    "gpt-image-2",
]
models_csv = ",".join(models)

channel_info_blob = (
    '{"is_multi_key":true,'
    f'"multi_key_size":{len(keys)},'
    '"multi_key_status_list":{},'
    '"multi_key_disabled_reason":{},'
    '"multi_key_disabled_time":{},'
    '"multi_key_polling_index":0,'
    '"multi_key_mode":"random"}'
).encode("utf-8")

setting_legacy = '{"force_format":false,"thinking_to_content":false,"proxy":"","pass_through_body_enabled":false,"system_prompt":"","system_prompt_override":false}'
settings_json = '{"allow_service_tier":false,"disable_store":false,"allow_safety_identifier":false,"allow_include_obfuscation":false,"upstream_model_update_check_enabled":false,"upstream_model_update_auto_sync_enabled":false,"upstream_model_update_ignored_models":[],"upstream_model_update_last_detected_models":[],"upstream_model_update_last_check_time":0}'

now = int(time.time())
con = sqlite3.connect(DB, timeout=10)
con.execute("PRAGMA busy_timeout=10000")
cur = con.cursor()

existing = cur.execute("SELECT id FROM channels WHERE name='hhhl-gpt'").fetchone()
if existing:
    print(f"channel hhhl-gpt already exists id={existing[0]}, aborting")
    raise SystemExit(2)

cur.execute("SELECT COALESCE(MAX(id),0)+1 FROM channels")
next_id = cur.fetchone()[0]

cur.execute("""
INSERT INTO channels
(id, type, key, open_ai_organization, test_model, status, name, weight,
 created_time, test_time, response_time, base_url, other, balance,
 balance_updated_time, models, "group", used_quota, model_mapping,
 status_code_mapping, priority, auto_ban, other_info, tag, setting,
 param_override, header_override, remark, channel_info, settings)
VALUES (?, 1, ?, '', '', 1, 'hhhl-gpt', 1,
        ?, 0, 0, 'https://dc.hhhl.cc', '', 0,
        0, ?, 'default', 0, '',
        '', 0, 1, '', '', ?,
        '', '', '', ?, ?)
""", (next_id, key_blob, now, models_csv, setting_legacy, sqlite3.Binary(channel_info_blob), settings_json))

con.commit()
row = cur.execute("SELECT id, name, status, auto_ban, typeof(channel_info), length(channel_info), length(key) FROM channels WHERE id=?", (next_id,)).fetchone()
print("inserted:", row)
con.close()
