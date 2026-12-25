"""圣诞抽签。先固定名单，再用指定轮次的公共随机数揭晓。"""
import csv
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

POST = "https://www.threads.com/@ottobbbb/post/DhW0gmCk4ac"
TZ = timezone(timedelta(hours=8))
MODES = {"demo": ("13:30", 6758258), "final": ("21:00", 6759116)}


def roster(folder):
    cutoff, _ = MODES[folder.name]
    records = json.loads((folder / "source.json").read_text("utf8"))
    seen = {}
    for user, code, clock, text in records:
        if not (re.fullmatch(r"[\w.]+", user, re.ASCII)
                and re.fullmatch(r"[\w-]{11}", code, re.ASCII)
                and re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", clock)):
            raise ValueError(f"检查原记录 {code}")
        user = user.lower()
        if user == "ottobbbb" or not "11:32" <= clock < cutoff:
            continue
        row = (user, code, clock, text)
        if seen.setdefault(code, row) != row:
            raise ValueError(f"回复内容冲突 {code}")
    replies = sorted(seen.values(), key=lambda r: (r[2], r[1]))
    users = sorted({r[0] for r in replies})
    if not 0 < len(users) <= 65536:
        raise ValueError("请核对人数")
    return users, replies


def freeze(path, content):
    if not path.exists():
        with path.open("xb") as f:
            f.write(content)
    if path.read_bytes() != content:
        raise ValueError(f"{path} 与已保存的版本不一致，已停止")


def choose(hex_value, count):
    # 只使用能平分为 count 份的范围，避免取余偏差。
    for i in range(0, len(hex_value), 4):
        number = int(hex_value[i:i+4], 16)
        if number < 65536 // count * count:
            return i // 4 + 1, number, number % count + 1
    raise ValueError("本轮无可用数字，停止抽取")


def main(mode, action):
    folder = Path(mode)
    cutoff, rnd = MODES[mode]
    if datetime.now(TZ) < datetime.fromisoformat(f"2026-12-25T{cutoff}+08:00"):
        raise ValueError("尚未截止")
    users, replies = roster(folder)
    entries = "".join(u+"\n" for u in users).encode()
    digest = hashlib.sha256(entries).hexdigest()
    if mode == "demo" and digest != "d3adbff9a28d9e4ab34b989cb65fd87726ad8d60b4a8775995dc8becb5e7a8ce":
        raise ValueError("演示名单指纹不匹配")
    if action == "prepare":
        freeze(folder / "entries.txt", entries)
        ids = {u: i for i, u in enumerate(users, 1)}
        with (folder / "replies.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["抽签编号", "账号", "北京时间", "回复内容", "原回复"])
            for u, code, clock, text in replies:
                safe = "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text
                writer.writerow([ids[u], u, f"2026-12-25 {clock}", safe, f"https://www.threads.com/@{u}/post/{code}"])
        print(len(users), len(replies), digest)
        return
    if action != "draw" or (folder / "entries.txt").read_bytes() != entries:
        raise ValueError("请先核对固定名单")
    url = f"https://api.drand.sh/public/{rnd}"
    cache = folder / "beacon.json"
    raw = cache.read_bytes() if cache.exists() else subprocess.check_output(
        ["curl.exe", "-fsSL", "--max-time", "20", url])
    beacon = json.loads(raw)
    value = beacon["randomness"]
    if beacon["round"] != rnd or hashlib.sha256(bytes.fromhex(beacon["signature"])).hexdigest() != value:
        raise ValueError("随机数校验失败")
    freeze(cache, raw)
    group, number, ticket = choose(value, len(users))
    winner = users[ticket-1]
    reply = next(r for r in replies if r[0] == winner)
    result = dict(mode=mode, post=POST, cutoff=f"2026-12-25T{cutoff}:00+08:00",
                  participants=len(users), replies=len(replies), entries_sha256=digest,
                  round_url=url, randomness=value, group=group, number=number,
                  ticket=ticket, user=winner, text=reply[3],
                  link=f"https://www.threads.com/@{winner}/post/{reply[1]}")
    output = json.dumps(result, ensure_ascii=False, indent=2)
    freeze(folder / "result.json", output.encode())
    # 复核演示时不可覆盖已经生成的正式网页。
    if mode == "final" or not Path("final/result.json").exists():
        site = Path("docs")
        payload = json.dumps(dict(result=result, replies=replies), ensure_ascii=False)
        (site / "data.js").write_text("const drawData = " + payload + ";\n", "utf8")
        (site / "entries.txt").write_bytes(entries)
    print(output)


if __name__ == "__main__":
    main(*sys.argv[1:])
