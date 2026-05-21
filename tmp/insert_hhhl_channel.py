import sqlite3, json, time, sys

DB = r"D:\Codex\new-api\data\one-api.db"
KEYS_FILE = r"C:\Users\Elevoc\AppData\Local\Temp\hhhl_keys.txt"

with open(KEYS_FILE, "r", encoding="utf-8") as f:
    keys = [ln.strip() for ln in f if ln.strip().startswith("sk-")]

assert len(keys) == 200, f"expected 200 keys, got {len(keys)}"

key_blob = "\n".join(keys)

models = [
    "gpt-5", "gpt-5.1", "gpt-5.2", "gpt-5.3-codex", "gpt-5.3-codex-spark",
    "gpt-5.4", "gpt-5.4-mini", "gpt-5.5", "gpt-5-codex", "gpt-5-codex-mini",
    "gpt-5.1-codex", "gpt-5.1-codex-mini", "gpt-5.1-codex-max", "gpt-5.2-codex",
    "gpt-image-2",
]
models_csv = ",".join(models)

channel_info = json.dumps({
    "is_multi_key": True,
    "multi_key_size": 200,
    "multi_key_status_list": None,
    "multi_key_polling_index": 0,
    "multi_key_mode": "random",
}, ensure_ascii=False)

settings = json.dumps({
    "allow_service_tier": False, "disable_store": False,
    "allow_safety_identifier": False, "allow_include_obfuscation": False,
    "upstream_model_update_check_enabled": False,
    "upstream_model_update_auto_sync_enabled": False,
    "upstream_model_update_ignored_models": [],
    "upstream_model_update_last_detected_models": [],
    "upstream_model_update_last_check_time": 0,
}, ensure_ascii=False)

setting_legacy = json.dumps({
    "force_format": False, "thinking_to_content": False, "proxy": "",
    "pass_through_body_enabled": False, "system_prompt": "",
    "system_prompt_override": False,
}, ensure_ascii=False)

now = int(time.time())

con = sqlite3.connect(DB, timeout=10)
con.execute("PRAGMA busy_timeout=10000")
cur = con.cursor()

cur.execute("SELECT COALESCE(MAX(id),0)+1 FROM channels")
next_id = cur.fetchone()[0]

cur.execute("SELECT id FROM channels WHERE name=?", ("hhhl-gpt",))
existing = cur.fetchone()
if existing:
    print(f"channel 'hhhl-gpt' already exists with id={existing[0]}, aborting (run delete first if you want to recreate)")
    sys.exit(2)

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
""", (next_id, key_blob, now, models_csv, setting_legacy, channel_info, settings))

con.commit()
print(f"inserted channel id={next_id} name=hhhl-gpt with {len(keys)} keys, models={len(models)}")

cur.execute("SELECT id, name, type, status, length(key), models, base_url, channel_info FROM channels WHERE id=?", (next_id,))
row = cur.fetchone()
print("verify:", row)
con.close()
