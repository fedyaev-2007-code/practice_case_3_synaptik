"""Извлекает строки тарификации трафика из logs.zip в data/traffic_rows.csv.

Читает только строки с маркером 'Traffic info changed', поэтому не декодирует
остальные 10 ГБ текста. Полный проход по архиву занимает несколько минут.
"""
import csv
import io
import os
import re
import zipfile

from common import DUMP, OUT

SOURCE = os.path.join(DUMP, "logs.zip")
TARGET = os.path.join(OUT, "traffic_rows.csv")
TIMESTAMP = re.compile(r"^\s*(\d{4}-\d{2}-\d{2}T[\d:.]+)")
MARKER = "Traffic info changed:"


def main():
    os.makedirs(OUT, exist_ok=True)
    result = []
    z = zipfile.ZipFile(SOURCE)
    for entry in z.infolist():
        user_id = entry.filename.split("/")[1]
        data = z.read(entry)
        if data[:2] != b"PK":
            continue
        try:
            inner = zipfile.ZipFile(io.BytesIO(data))
        except zipfile.BadZipFile:
            continue
        for item in inner.infolist():
            if not item.filename.lower().endswith((".txt", ".log")):
                continue
            buffer = inner.read(item)
            if b"Traffic info changed" not in buffer:
                continue
            for raw in buffer.split(b"\n"):
                if b"Traffic info changed" not in raw:
                    continue
                line = raw.decode("utf-8", "replace")
                found = TIMESTAMP.match(line)
                if not found:
                    continue
                tail = line[line.find(MARKER) + len(MARKER):].strip()
                parts = tail.split(" bytes limit,")
                if len(parts) != 2:
                    continue
                limit = parts[0].strip()
                used = parts[1].strip().split(" ")[0]
                try:
                    used = int(used)
                except ValueError:
                    continue
                result.append([user_id, found.group(1), limit, used])
    with open(TARGET, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["user_id", "timestamp", "limit_bytes", "used_bytes"])
        writer.writerows(result)
    print("rows", len(result), "users", len({r[0] for r in result}))


if __name__ == "__main__":
    main()
