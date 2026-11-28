"""Кейс 3. Гипотезы: продуктовый микс, когорты, причины отказов, реклама, трафик."""
import collections
import csv
import json
import os

from common import DUMP, ORDERS, PAYMENT_METHODS, TRANSACTIONS, USERS, parse_dt, pct, rows, write_csv

# продуктовый микс
product = collections.Counter()
for r in rows("orders.csv", ORDERS):
    product[r["product_id"]] += 1
total = sum(product.values())
mix = [["Lite", product["5"], round(product["5"] / total * 100, 1)],
       ["Silver", product["2"], round(product["2"] / total * 100, 1)],
       ["Gold", product["3"], round(product["3"] / total * 100, 1)],
       ["Diamond", product["4"], round(product["4"] / total * 100, 1)]]
write_csv("product_mix.csv", ["product", "orders", "share"], mix)

# когорты: аккаунты, клиенты, покупатели тарифа
first_tariff = {}
for r in rows("orders.csv", ORDERS):
    if r["status"] == "paid" and r["trial"] != "t":
        u, t = r["user_id"], parse_dt(r["created_at"])
        if t and (u not in first_tariff or t < first_tariff[u]):
            first_tariff[u] = t
cohort = collections.defaultdict(lambda: [0, 0, 0])
total_users = 0
for r in rows("users.csv", USERS):
    total_users += 1
    m = r["created_at"][:7]
    cohort[m][0] += 1
    if r["role"] == "client":
        cohort[m][1] += 1
    if r["id"] in first_tariff:
        cohort[m][2] += 1
cohort_rows = [[m, v[0], v[1], v[2], round(v[2] / v[0] * 100, 2) if v[0] else 0] for m, v in sorted(cohort.items())]
write_csv("cohorts.csv", ["month", "accounts", "clients", "buyers", "conversion_percent"], cohort_rows)

# причины отказов
reasons, parties, methods = collections.Counter(), collections.Counter(), collections.Counter()
for r in rows("transactions.csv", TRANSACTIONS):
    if r["status"] != "failed":
        continue
    try:
        j = json.loads(r["raw_response_payment"]) if r["raw_response_payment"] else {}
    except Exception:
        j = {}
    cd = j.get("cancellation_details") or {}
    if cd:
        reasons[cd.get("reason") or "нет"] += 1
        parties[cd.get("party") or "нет"] += 1
        pm = j.get("payment_method") or {}
        methods[pm.get("type") or ("card" if "card" in pm else "нет")] += 1
reason_total = sum(reasons.values())
reason_rows = [[k, v, round(v / reason_total * 100, 1)] for k, v in reasons.most_common()]
write_csv("payment_reasons.csv", ["reason", "count", "share_percent"], reason_rows)

# реклама: доля покупателей тарифа среди зрителей и остальных
paid = set(first_tariff)
viewers = set()
with open(os.path.join(DUMP, "adv_view_history.csv"), newline="", encoding="utf-8", errors="replace") as f:
    for line in csv.reader(f, delimiter=";"):
        if len(line) >= 3:
            viewers.add(line[1])
viewer_paid = len(viewers & paid)
non_viewers = max(1, total_users - len(viewers))
print("ads viewers", len(viewers), "tariff buyers among them", round(viewer_paid / max(1, len(viewers)) * 100, 2),
      "non-viewers tariff buyers", round(len(paid - viewers) / non_viewers * 100, 2))

# трафик из data/traffic_rows.csv, если он собран extract_traffic.py
traffic_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "traffic_rows.csv")
traffic_rows = []
limits = collections.Counter()
if os.path.exists(traffic_path):
    with open(traffic_path, newline="", encoding="utf-8") as f:
        for line in csv.reader(f):
            if len(line) < 4 or line[0] == "user_id":
                continue
            uid, ts, lim, used = line[0], line[1], line[2], int(line[3])
            traffic_rows.append((uid, ts, used))
            limits[lim] += 1
    per_day = collections.defaultdict(dict)
    for uid, ts, used in traffic_rows:
        day = ts[:10]
        per_day[uid][day] = max(per_day[uid].get(day, 0), used)
    points = []
    for days in per_day.values():
        values = [v for v in days.values() if v > 0]
        if len(values) >= 3:
            points.extend(values)
    mb = 1024 * 1024
    thresholds = [0.5, 1, 1.5, 2, 3.5, 5]
    rows_out = [[t, round(sum(1 for v in points if v <= t * 1024 * mb) / max(1, len(points)) * 100, 1)] for t in thresholds]
    write_csv("traffic_limits.csv", ["threshold_gb", "share_of_days_below"], rows_out)
    print("traffic points", len(points), "limits", limits.most_common(4))

# сводка гипотез
summary = [
    ["1", "Новые аккаунты ради повторного триала", "частично", "309 групп устройств, 759 аккаунтов"],
    ["2", "Лимиты 500 МБ / 15 ГБ занижены", "подтверждена", "500 МБ - 16 245 записей, 42,6 % дней упираются"],
    ["3", "Долгое бесплатное использование", "опровергнута", "медиана до покупки 3,0 дня"],
    ["4", "Типовые ошибки - сетевой паттерн", "подтверждена", "676 из 787 клиентов"],
    ["5", "Потери на неудачных оплатах", "подтверждена", "43,6 % неудач, 82,9 % - недостаточно средств"],
    ["6", "Отток после первой оплаты", "подтверждена", "85 % подписок отключены"],
]
write_csv("hypotheses.csv", ["id", "hypothesis", "verdict", "key_metric"], summary)
print("cohorts", len(cohort_rows), "reasons", reason_rows[:5])
