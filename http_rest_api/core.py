"""In-process REST router, pagination, and token-bucket rate limiter.

Fictional NorthHarvest orders API. No server, no network.
"""
import math


class Router:
    def __init__(self):
        self.routes = []  # (method, segments, handler)

    def add(self, method, pattern, handler):
        segments = [s for s in pattern.split("/") if s]
        self.routes.append((method.upper(), segments, handler))

    def dispatch(self, method, path, body=None, query=None):
        method = method.upper()
        segments = [s for s in path.split("/") if s]
        path_matched = False
        for route_method, pattern, handler in self.routes:
            params = self._match(pattern, segments)
            if params is None:
                continue
            path_matched = True
            if route_method != method:
                continue
            return handler(params=params, body=body or {}, query=query or {})
        if path_matched:
            return response(405, {"error": "method not allowed"})
        return response(404, {"error": "not found"})

    @staticmethod
    def _match(pattern, segments):
        if len(pattern) != len(segments):
            return None
        params = {}
        for want, got in zip(pattern, segments):
            if want.startswith("{") and want.endswith("}"):
                params[want[1:-1]] = got
            elif want != got:
                return None
        return params


def response(status, body, headers=None):
    return {"status": status, "body": body, "headers": headers or {}}


def paginate(items, page=1, page_size=10):
    """Offset pagination with validation; page numbers start at 1."""
    if page < 1:
        return response(400, {"error": "page must be at least 1"})
    if page_size < 1 or page_size > 100:
        return response(400, {"error": "page_size must be between 1 and 100"})
    total = len(items)
    total_pages = math.ceil(total / page_size) if total else 0
    start = (page - 1) * page_size
    return response(200, {
        "items": items[start:start + page_size],
        "page": page, "page_size": page_size,
        "total_items": total, "total_pages": total_pages,
        "has_next": page < total_pages,
    })


class TokenBucket:
    """Rate limiter with an injected clock (seconds, any epoch)."""

    def __init__(self, capacity, refill_per_second):
        if capacity < 1 or refill_per_second <= 0:
            raise ValueError("capacity >= 1 and refill > 0 required")
        self.capacity = capacity
        self.refill = refill_per_second
        self.tokens = float(capacity)
        self.last_seen = None

    def allow(self, now, cost=1):
        if self.last_seen is not None and now > self.last_seen:
            self.tokens = min(self.capacity,
                              self.tokens + (now - self.last_seen) * self.refill)
        self.last_seen = now
        if self.tokens >= cost:
            self.tokens -= cost
            return True
        return False

    def retry_after_seconds(self, cost=1):
        if self.tokens >= cost:
            return 0.0
        return (cost - self.tokens) / self.refill


def build_northharvest_api(rate_capacity=5, refill_per_second=1.0):
    """Wire a tiny orders API; returns (router, store, bucket)."""
    store = {"orders": [
        {"id": "NH-1001", "item": "oats", "qty": 3},
        {"id": "NH-1002", "item": "honey", "qty": 2},
        {"id": "NH-1003", "item": "flour", "qty": 1},
    ], "next_id": 1004}
    bucket = TokenBucket(rate_capacity, refill_per_second)
    router = Router()

    def list_orders(params, body, query):
        return paginate(store["orders"],
                        page=int(query.get("page", 1)),
                        page_size=int(query.get("page_size", 10)))

    def get_order(params, body, query):
        for order in store["orders"]:
            if order["id"] == params["id"]:
                return response(200, order)
        return response(404, {"error": "order not found"})

    def create_order(params, body, query):
        if not body.get("item") or not isinstance(body.get("qty"), int) or body["qty"] < 1:
            return response(400, {"error": "item and positive integer qty required"})
        order = {"id": f"NH-{store['next_id']}", "item": body["item"], "qty": body["qty"]}
        store["next_id"] += 1
        store["orders"].append(order)
        return response(201, order, headers={"Location": f"/orders/{order['id']}"})

    router.add("GET", "/orders", list_orders)
    router.add("GET", "/orders/{id}", get_order)
    router.add("POST", "/orders", create_order)
    return router, store, bucket


def handle(router, bucket, method, path, now, body=None, query=None):
    """Rate-limit first (429), then route."""
    if not bucket.allow(now):
        return response(429, {"error": "too many requests"},
                        headers={"Retry-After": str(math.ceil(bucket.retry_after_seconds()))})
    return router.dispatch(method, path, body=body, query=query)
