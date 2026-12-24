import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from http_rest_api.core import build_northharvest_api, handle, paginate
router, store, bucket = build_northharvest_api(rate_capacity=2)
assert handle(router, bucket, "GET", "/orders/NH-1001", now=0)["status"] == 200
assert handle(router, bucket, "GET", "/nope", now=0)["status"] == 404
assert handle(router, bucket, "GET", "/orders", now=0)["status"] == 429
assert paginate(list(range(25)), page=3, page_size=10)["body"]["items"] == [20, 21, 22, 23, 24]
print("PASS http/rest gate: routing, status codes, pagination, rate limit verified")
