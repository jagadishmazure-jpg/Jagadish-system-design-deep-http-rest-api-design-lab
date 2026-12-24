import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from http_rest_api.core import build_northharvest_api, handle
router, store, bucket = build_northharvest_api(rate_capacity=10, refill_per_second=1.0)
for method, path, body in [
    ("GET", "/orders", None),
    ("GET", "/orders/NH-1002", None),
    ("GET", "/orders/NH-9999", None),
    ("POST", "/orders", {"item": "jam", "qty": 4}),
    ("POST", "/orders", {"item": "jam"}),
    ("DELETE", "/orders", None),
]:
    r = handle(router, bucket, method, path, now=0, body=body)
    print(f"{method:6s} {path:16s} -> {r['status']} {r['body']} headers={r['headers']}")
r = handle(router, bucket, "GET", "/orders", now=0, query={"page": 2, "page_size": 2})
print("paginated page 2:", r["status"], r["body"])
print("Note: in-process router simulation; no server or network.")
