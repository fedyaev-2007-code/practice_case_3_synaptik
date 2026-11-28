import csv
import datetime as dt
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.environ.get("DUMP_DIR", os.path.join(ROOT, "raw"))
OUT = os.environ.get("OUT_DIR", os.path.join(ROOT, "data"))

ORDERS = "id user_id product_id amount status created_at updated_at pre_payment trial period_id provider_id".split()
USERS = ("id name email password is_verified created_at updated_at deleted_at logout_at trial_used_at "
         "remna_id remna_short_id referrer_user_id referal_balance role referral_config_id dashamail_id "
         "segment_id ga4_client_id is_was_guest beta_tester appmetrica_device_id appmetrica_profile_id").split()
TRANSACTIONS = "id order_id amount payment_link status raw_response_payment created_at updated_at".split()
SUBSCRIBE = ("id user_id product_id expired_time created_at order_id disabled_at next_product_id "
             "pre_payment pre_payment_notification next_period_id").split()
SESSIONS = "id user_id device_id created_at last_accessed_at revoked_at ip_address user_agent expired_at".split()
DEVICES = ("id user_id device_identifier device_name client_type os last_seen in_sub brand "
           "fcm_push_token hms_push_token push_tokens_updated_at").split()
PAYMENT_METHODS = "id user_id payment_method_id disabled_at created_at updated_at card_info provider_id".split()


def rows(name, cols):
    path = os.path.join(DUMP, name)
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for line in csv.reader(f, delimiter=";"):
            if not line:
                continue
            line[0] = line[0].lstrip("\ufeff")
            if len(line) < len(cols):
                line += [""] * (len(cols) - len(line))
            yield dict(zip(cols, line))


def parse_dt(value):
    try:
        return dt.datetime.fromisoformat(value[:19])
    except Exception:
        return None


def pct(values, p):
    if not values:
        return None
    a = sorted(values)
    k = (len(a) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(a) - 1)
    return a[f] + (a[c] - a[f]) * (k - f)


def write_csv(name, header, data):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(data)
