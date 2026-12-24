import pytest
from http_rest_api.core import (Router, response, paginate, TokenBucket,
    build_northharvest_api, handle)

def api():
    return build_northharvest_api()

def test_list_orders_200():
    router, _, _ = api()
    r = router.dispatch("GET", "/orders")
    assert r["status"] == 200 and r["body"]["total_items"] == 3

def test_get_order_by_id():
    router, _, _ = api()
    r = router.dispatch("GET", "/orders/NH-1002")
    assert r["status"] == 200 and r["body"]["item"] == "honey"

def test_get_missing_order_404():
    router, _, _ = api()
    assert router.dispatch("GET", "/orders/NH-9999")["status"] == 404

def test_unknown_path_404():
    router, _, _ = api()
    assert router.dispatch("GET", "/customers")["status"] == 404

def test_wrong_method_405():
    router, _, _ = api()
    assert router.dispatch("DELETE", "/orders")["status"] == 405

def test_create_order_201_with_location():
    router, store, _ = api()
    r = router.dispatch("POST", "/orders", body={"item": "jam", "qty": 4})
    assert r["status"] == 201
    assert r["headers"]["Location"] == "/orders/NH-1004"
    assert len(store["orders"]) == 4

def test_create_order_validation_400():
    router, _, _ = api()
    assert router.dispatch("POST", "/orders", body={"item": "jam"})["status"] == 400
    assert router.dispatch("POST", "/orders", body={"item": "jam", "qty": 0})["status"] == 400

def test_pagination_first_page():
    r = paginate(list(range(25)), page=1, page_size=10)
    assert r["body"]["items"] == list(range(10))
    assert r["body"]["total_pages"] == 3 and r["body"]["has_next"] is True

def test_pagination_last_page_partial():
    r = paginate(list(range(25)), page=3, page_size=10)
    assert r["body"]["items"] == [20, 21, 22, 23, 24]
    assert r["body"]["has_next"] is False

def test_pagination_beyond_end_is_empty_not_error():
    r = paginate(list(range(5)), page=9, page_size=10)
    assert r["status"] == 200 and r["body"]["items"] == []

def test_pagination_bad_page_400():
    assert paginate([1], page=0)["status"] == 400

def test_pagination_bad_page_size_400():
    assert paginate([1], page_size=0)["status"] == 400
    assert paginate([1], page_size=101)["status"] == 400

def test_pagination_empty_collection():
    r = paginate([], page=1, page_size=10)
    assert r["body"]["total_pages"] == 0 and r["body"]["items"] == []

def test_rate_limiter_allows_burst_to_capacity():
    bucket = TokenBucket(capacity=3, refill_per_second=1.0)
    assert [bucket.allow(now=0) for _ in range(3)] == [True, True, True]
    assert bucket.allow(now=0) is False

def test_rate_limiter_refills_over_time():
    bucket = TokenBucket(capacity=2, refill_per_second=1.0)
    bucket.allow(0); bucket.allow(0)
    assert bucket.allow(0) is False
    assert bucket.allow(2) is True

def test_rate_limiter_never_exceeds_capacity():
    bucket = TokenBucket(capacity=2, refill_per_second=10.0)
    bucket.allow(0)
    assert [bucket.allow(100) for _ in range(3)] == [True, True, False]

def test_retry_after_positive_when_empty():
    bucket = TokenBucket(capacity=1, refill_per_second=0.5)
    bucket.allow(0)
    assert bucket.retry_after_seconds() == pytest.approx(2.0)

def test_handle_returns_429_when_limited():
    router, _, bucket = build_northharvest_api(rate_capacity=1)
    assert handle(router, bucket, "GET", "/orders", now=0)["status"] == 200
    r = handle(router, bucket, "GET", "/orders", now=0)
    assert r["status"] == 429 and "Retry-After" in r["headers"]

def test_router_path_params_extracted():
    router = Router()
    router.add("GET", "/stores/{store}/orders/{id}",
               lambda params, body, query: response(200, params))
    r = router.dispatch("GET", "/stores/north/orders/NH-1")
    assert r["body"] == {"store": "north", "id": "NH-1"}

def test_token_bucket_validation():
    with pytest.raises(ValueError):
        TokenBucket(capacity=0, refill_per_second=1.0)
