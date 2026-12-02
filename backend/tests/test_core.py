"""Core acceptance tests using isolated on-disk SQLite databases.

Run from repository root: python -m unittest discover -s backend/tests -v
No external services or personal location data are used.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import math
import sqlite3
import unittest

from fastapi.testclient import TestClient

from backend.app.db import Database
from backend.app.geo import EARTH_RADIUS_KM, haversine_km, within_radius
from backend.app.main import create_app
from backend.app.seed import seed_if_needed, reset_demo
from backend.app.service import coupon_state, timestamp, utc_now


class CoreAPITests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db_path = Path(self.tmp.name) / "test.db"
        self.app = create_app(self.db_path, seed_data=False)
        self.client = self.enterContext(TestClient(self.app))
        self.store = self.create_store(0, 0)
        self.product = self.client.post("/api/admin/products", json={
            "name": "测试拿铁", "category": "咖啡茶饮", "price_cents": 3000, "status": "active",
        }).json()

    def create_store(self, lat=0, lng=0, status="active"):
        response = self.client.post("/api/admin/stores", json={
            "name": "测试门店", "address": "虚构测试地址", "lat": lat, "lng": lng, "status": status,
        })
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def coupon_data(self, **overrides):
        now = utc_now()
        data = {
            "name": "测试优惠券", "category": "咖啡茶饮", "type": "amount", "amount_cents": 1000,
            "discount_percent": None, "min_spend_cents": 3000, "stock_total": 20,
            "start_at": timestamp(now - timedelta(days=1)), "end_at": timestamp(now + timedelta(days=7)),
            "status": "active", "description": "仅用于核心测试", "store_ids": [self.store["id"]],
            "product_ids": [self.product["id"]],
        }
        data.update(overrides)
        return data

    def create_coupon(self, **overrides):
        response = self.client.post("/api/admin/coupons", json=self.coupon_data(**overrides))
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def nearby(self, lat=0, lng=0, consumer="demo-guest"):
        response = self.client.get("/api/coupons", params={"lat": lat, "lng": lng}, headers={"X-Consumer-ID": consumer})
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def claim(self, coupon_id, consumer="demo-guest", lat=0, lng=0):
        return self.client.post(f"/api/coupons/{coupon_id}/claim", json={"lat": lat, "lng": lng}, headers={"X-Consumer-ID": consumer})

    def test_unrounded_inclusive_five_kilometer_boundary(self):
        # At the equator these generated latitudes yield exact 5.0 in this formula.
        for distance in (4.999999, 5.0, 5.000001):
            with self.subTest(distance=distance):
                lat = math.degrees(distance / EARTH_RADIUS_KM)
                self.assertAlmostEqual(haversine_km(0, 0, lat, 0), distance, places=12)
                store = self.create_store(lat, 0)
                coupon = self.create_coupon(store_ids=[store["id"]])
                ids = [row["id"] for row in self.nearby()["items"]]
                expected = distance <= 5.0
                self.assertEqual(coupon["id"] in ids, expected)
                response = self.claim(coupon["id"])
                self.assertEqual(response.status_code, 201 if expected else 403)
        self.assertTrue(within_radius(5.0))
        self.assertFalse(within_radius(5.00000001))

    def test_multi_store_coupon_is_unique_and_sorted_by_nearest(self):
        store2 = self.create_store(0.01, 0)
        store3 = self.create_store(0.02, 0)
        farther = self.create_coupon(name="较远优惠券", store_ids=[store3["id"]])
        nearer = self.create_coupon(name="多门店优惠券", store_ids=[self.store["id"], store2["id"]])
        items = self.nearby()["items"]
        self.assertEqual([row["id"] for row in items], [nearer["id"], farther["id"]])
        self.assertEqual(items[0]["nearby_store_count"], 2)
        self.assertEqual(items[0]["nearest_store"]["id"], self.store["id"])

    def test_empty_region_has_real_empty_state_payload(self):
        self.create_coupon()
        result = self.nearby(45, 90)
        self.assertEqual(result["items"], [])
        self.assertEqual(result["nearby_store_count"], 0)
        self.assertEqual(result["total"], 0)

    def test_expired_upcoming_disabled_and_exhausted_are_not_claimable(self):
        now = utc_now()
        invalid = [
            self.create_coupon(start_at=timestamp(now - timedelta(days=5)), end_at=timestamp(now - timedelta(days=1))),
            self.create_coupon(start_at=timestamp(now + timedelta(days=1)), end_at=timestamp(now + timedelta(days=5))),
            self.create_coupon(status="disabled"),
        ]
        exhausted = self.create_coupon(stock_total=1)
        self.assertEqual(self.claim(exhausted["id"], "someone-else").status_code, 201)
        invalid.append(exhausted)
        for coupon in invalid:
            with self.subTest(coupon=coupon["id"]):
                self.assertEqual(self.claim(coupon["id"]).status_code, 409)
        self.assertEqual(self.nearby()["items"], [])

    def test_claim_updates_stock_record_and_wallet_then_rejects_duplicate(self):
        coupon = self.create_coupon(stock_total=3)
        first = self.claim(coupon["id"])
        self.assertEqual(first.status_code, 201)
        self.assertEqual(first.json()["coupon"]["remaining_stock"], 2)
        self.assertTrue(first.json()["coupon"]["claimed"])
        self.assertFalse(first.json()["coupon"]["eligible"])
        self.assertEqual(self.claim(coupon["id"]).status_code, 409)
        claims = self.client.get("/api/admin/claims").json()
        self.assertEqual(claims["total"], 1)
        mine = self.client.get("/api/me/coupons").json()["items"]
        self.assertEqual(mine[0]["wallet_status"], "valid")
        self.assertEqual(mine[0]["claim_id"], first.json()["claim"]["id"])
        self.assertEqual(self.nearby()["items"][0]["remaining_stock"], 2)

    def test_sold_out_coupon_remains_valid_for_its_owner(self):
        coupon = self.create_coupon(stock_total=1)
        self.assertEqual(self.claim(coupon["id"]).status_code, 201)
        mine = self.client.get("/api/me/coupons").json()["items"][0]
        self.assertEqual(mine["state"], "sold_out")
        self.assertEqual(mine["wallet_status"], "valid")
        self.assertTrue(self.nearby()["items"][0]["claimed"])
        self.assertEqual(self.nearby(consumer="another-user")["items"], [])

    def test_outside_range_cannot_claim_direct_api_and_stock_is_unchanged(self):
        coupon = self.create_coupon()
        self.assertEqual(self.claim(coupon["id"], lat=50, lng=50).status_code, 403)
        self.assertEqual(self.client.get("/api/admin/claims").json()["total"], 0)
        self.assertEqual(self.client.get(f"/api/coupons/{coupon['id']}").json()["claimed_count"], 0)

    def test_invalid_coordinates_are_rejected_for_queries_and_claims(self):
        coupon = self.create_coupon()
        pairs = [(91, 0), (-91, 0), (0, 181), (0, -181), ("nan", 0), (0, "inf"), ("not-a-number", 0)]
        for lat, lng in pairs:
            with self.subTest(lat=lat, lng=lng):
                self.assertEqual(self.client.get("/api/coupons", params={"lat": lat, "lng": lng}).status_code, 422)
                self.assertEqual(self.claim(coupon["id"], lat=lat, lng=lng).status_code, 422)
        self.assertEqual(self.client.get(f"/api/coupons/{coupon['id']}?lat=0").status_code, 422)
        self.assertEqual(self.claim(coupon["id"], lat=True).status_code, 422)

    def test_admin_store_association_and_coordinates_change_matching(self):
        coupon = self.create_coupon()
        remote = self.create_store(30, 30)
        self.assertEqual(self.nearby()["total"], 1)
        updated = self.client.put(f"/api/admin/coupons/{coupon['id']}", json=self.coupon_data(store_ids=[remote["id"]]))
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(self.nearby()["total"], 0)
        move = self.client.put(f"/api/admin/stores/{remote['id']}", json={
            "name": remote["name"], "address": remote["address"], "lat": 0.01, "lng": 0, "status": "active",
        })
        self.assertEqual(move.status_code, 200)
        self.assertEqual(self.nearby()["total"], 1)
        self.client.patch(f"/api/admin/stores/{remote['id']}/status", json={"status": "disabled"})
        self.assertEqual(self.nearby()["total"], 0)
        self.assertEqual(self.claim(coupon["id"]).status_code, 403)

    def test_detail_includes_all_products_and_nearby_remote_disabled_stores(self):
        second = self.client.post("/api/admin/products", json={"name": "测试可颂", "category": "餐饮美食", "price_cents": 1800, "status": "active"}).json()
        far = self.create_store(30, 30)
        disabled = self.create_store(0, 0, "disabled")
        coupon = self.create_coupon(store_ids=[self.store["id"], far["id"], disabled["id"]], product_ids=[self.product["id"], second["id"]])
        detail = self.client.get(f"/api/coupons/{coupon['id']}?lat=0&lng=0").json()
        self.assertEqual(len(detail["stores"]), 3)
        self.assertEqual(detail["nearby_store_count"], 1)
        self.assertEqual([p["name"] for p in detail["products"]], ["测试拿铁", "测试可颂"])
        self.assertTrue(next(s for s in detail["stores"] if s["id"] == self.store["id"])["is_nearby"])
        self.assertFalse(next(s for s in detail["stores"] if s["id"] == disabled["id"])["is_nearby"])

    def test_claim_and_database_survive_app_restart_without_reseeding(self):
        coupon = self.create_coupon()
        self.assertEqual(self.claim(coupon["id"]).status_code, 201)
        with TestClient(create_app(self.db_path, seed_data=True)) as restarted:
            self.assertEqual(restarted.get("/api/me/coupons").json()["total"], 1)
            self.assertEqual(restarted.get("/api/admin/stores").json()["total"], 1)
            self.assertEqual(restarted.post(f"/api/coupons/{coupon['id']}/claim", json={"lat": 0, "lng": 0}).status_code, 409)

    def test_concurrent_consumers_cannot_oversubscribe_inventory(self):
        coupon = self.create_coupon(stock_total=3)
        with ThreadPoolExecutor(max_workers=12) as pool:
            results = list(pool.map(lambda i: self.claim(coupon["id"], f"concurrent-{i}").status_code, range(12)))
        self.assertEqual(results.count(201), 3, results)
        self.assertEqual(results.count(409), 9, results)
        with self.app.state.db.transaction() as conn:
            self.assertEqual(conn.execute("SELECT claimed_count FROM coupons WHERE id=?", (coupon["id"],)).fetchone()[0], 3)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM coupon_claims WHERE coupon_id=?", (coupon["id"],)).fetchone()[0], 3)

    def test_concurrent_duplicate_requests_create_exactly_one_claim(self):
        coupon = self.create_coupon(stock_total=20)
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _i: self.claim(coupon["id"], "same-user").status_code, range(8)))
        self.assertEqual(results.count(201), 1, results)
        self.assertEqual(results.count(409), 7, results)
        detail = self.client.get(f"/api/coupons/{coupon['id']}").json()
        self.assertEqual(detail["claimed_count"], 1)

    def test_unique_constraint_and_foreign_key_are_enforced(self):
        coupon = self.create_coupon()
        self.claim(coupon["id"])
        with self.assertRaises(sqlite3.IntegrityError):
            with self.app.state.db.transaction(write=True) as conn:
                conn.execute("INSERT INTO coupon_claims(coupon_id,consumer_id,claimed_at) VALUES(?,?,?)", (coupon["id"], "demo-guest", timestamp()))
        with self.assertRaises(sqlite3.IntegrityError):
            with self.app.state.db.transaction(write=True) as conn:
                conn.execute("DELETE FROM coupons WHERE id=?", (coupon["id"],))

    def test_delete_history_protection_and_unreferenced_entity_crud(self):
        coupon = self.create_coupon()
        self.assertEqual(self.client.delete(f"/api/admin/stores/{self.store['id']}").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/admin/products/{self.product['id']}").status_code, 409)
        self.claim(coupon["id"])
        self.assertEqual(self.client.delete(f"/api/admin/coupons/{coupon['id']}").status_code, 409)
        other = self.create_coupon()
        self.assertEqual(self.client.delete(f"/api/admin/coupons/{other['id']}").status_code, 200)
        unreferenced = self.create_store(1, 1)
        self.assertEqual(self.client.delete(f"/api/admin/stores/{unreferenced['id']}").status_code, 200)

    def test_money_stock_discount_and_time_validation(self):
        invalid = [
            {"amount_cents": -1}, {"amount_cents": 1000.1}, {"amount_cents": True}, {"stock_total": 0},
            {"stock_total": 1.5}, {"min_spend_cents": -1}, {"type": "discount", "amount_cents": None, "discount_percent": 100},
            {"type": "discount", "amount_cents": None, "discount_percent": 0},
            {"start_at": "2026-01-01T00:00:00", "end_at": "2026-01-02T00:00:00"},
            {"start_at": "2026-01-02T00:00:00Z", "end_at": "2026-01-01T00:00:00Z"},
            {"store_ids": []}, {"product_ids": []}, {"store_ids": [999999]}, {"product_ids": [999999]},
            {"name": "   "}, {"amount_cents": 5000, "min_spend_cents": 1000},
        ]
        for overrides in invalid:
            with self.subTest(overrides=overrides):
                self.assertEqual(self.client.post("/api/admin/coupons", json=self.coupon_data(**overrides)).status_code, 422)
        valid = self.create_coupon(type="discount", amount_cents=None, discount_percent=85)
        self.assertEqual(valid["discount_percent"], 85)

    def test_edit_cannot_reduce_stock_below_claims_or_partially_change_associations(self):
        coupon = self.create_coupon()
        self.claim(coupon["id"], "one")
        self.claim(coupon["id"], "two")
        self.assertEqual(self.client.put(f"/api/admin/coupons/{coupon['id']}", json=self.coupon_data(stock_total=1)).status_code, 422)
        self.assertEqual(self.client.put(f"/api/admin/coupons/{coupon['id']}", json=self.coupon_data(store_ids=[999999])).status_code, 422)
        detail = self.client.get(f"/api/coupons/{coupon['id']}").json()
        self.assertEqual(detail["store_ids"], [self.store["id"]])
        self.assertEqual(detail["stock_total"], 20)

    def test_category_filter_and_no_position_detail(self):
        self.create_coupon(category="咖啡茶饮")
        self.create_coupon(category="餐饮美食")
        response = self.client.get("/api/coupons", params={"lat": 0, "lng": 0, "category": "咖啡茶饮"})
        self.assertEqual(response.json()["total"], 1)
        detail = self.client.get("/api/coupons/1").json()
        self.assertIsNone(detail["nearest_store"])
        self.assertFalse(detail["eligible"])

    def test_unknown_api_is_json_404_and_invalid_identity_is_rejected(self):
        response = self.client.get("/api/not-a-real-endpoint")
        self.assertEqual(response.status_code, 404)
        self.assertIn("detail", response.json())
        self.assertEqual(self.client.get("/api/me/coupons", headers={"X-Consumer-ID": "bad user!"}).status_code, 422)

    def test_wallet_tracks_live_admin_terms_without_erasing_claim_history(self):
        coupon = self.create_coupon()
        claim = self.claim(coupon["id"]).json()["claim"]
        self.client.patch(f"/api/admin/coupons/{coupon['id']}/status", json={"status": "disabled"})
        wallet = self.client.get("/api/me/coupons").json()["items"][0]
        self.assertEqual(wallet["wallet_status"], "unavailable")
        self.assertEqual(wallet["claim_id"], claim["id"])
        self.assertEqual(wallet["claimed_at"], claim["claimed_at"])

    def test_wallet_supports_optional_coordinates_for_distance(self):
        coupon = self.create_coupon()
        self.assertEqual(self.claim(coupon["id"]).status_code, 201)
        no_coords = self.client.get("/api/me/coupons").json()["items"][0]
        self.assertIsNone(no_coords["nearest_store"])
        self.assertIsNone(no_coords["stores"][0]["distance_km"])
        with_coords = self.client.get("/api/me/coupons", params={"lat": 0, "lng": 0}).json()["items"][0]
        self.assertIsNotNone(with_coords["nearest_store"])
        self.assertEqual(with_coords["nearest_store"]["distance_km"], 0)
        self.assertEqual(with_coords["stores"][0]["distance_km"], 0)
        self.assertEqual(self.client.get("/api/me/coupons", params={"lat": 0}).status_code, 422)

    def test_admin_stores_and_products_report_coupon_count(self):
        stores_before = self.client.get("/api/admin/stores").json()["items"]
        products_before = self.client.get("/api/admin/products").json()["items"]
        self.assertEqual(stores_before[0]["coupon_count"], 0)
        self.assertEqual(products_before[0]["coupon_count"], 0)
        coupon = self.create_coupon()
        stores_mid = self.client.get("/api/admin/stores").json()["items"]
        products_mid = self.client.get("/api/admin/products").json()["items"]
        self.assertEqual(stores_mid[0]["coupon_count"], 1)
        self.assertEqual(products_mid[0]["coupon_count"], 1)
        self.assertEqual(self.client.delete(f"/api/admin/coupons/{coupon['id']}").status_code, 200)
        stores_after = self.client.get("/api/admin/stores").json()["items"]
        products_after = self.client.get("/api/admin/products").json()["items"]
        self.assertEqual(stores_after[0]["coupon_count"], 0)
        self.assertEqual(products_after[0]["coupon_count"], 0)


class DemoAndClockTests(unittest.TestCase):
    def test_seed_is_idempotent_preserves_changes_and_explicit_reset_restores(self):
        with TemporaryDirectory() as directory:
            db = Database(Path(directory) / "demo.db")
            db.initialize()
            self.assertTrue(seed_if_needed(db))
            with db.transaction(write=True) as conn:
                conn.execute("UPDATE stores SET name = '审核修改' WHERE id = 1")
            self.assertFalse(seed_if_needed(db))
            db.initialize()
            with db.transaction() as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM stores").fetchone()[0], 12)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM products").fetchone()[0], 16)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM coupons").fetchone()[0], 15)
                self.assertEqual(conn.execute("SELECT name FROM stores WHERE id=1").fetchone()[0], "审核修改")
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM coupon_claims WHERE consumer_id='demo-guest'").fetchone()[0], 2)
            reset_demo(db)
            with db.transaction() as conn:
                self.assertEqual(conn.execute("SELECT name FROM stores WHERE id=1").fetchone()[0], "日日咖啡 · 晴川店")
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM coupon_claims").fetchone()[0], 4)

    def test_start_inclusive_end_exclusive_utc_boundaries(self):
        now = utc_now()
        coupon = {"status": "active", "start_at": timestamp(now), "end_at": timestamp(now + timedelta(seconds=1)), "claimed_count": 0, "stock_total": 1}
        self.assertEqual(coupon_state(coupon, now), "available")
        self.assertEqual(coupon_state(coupon, now - timedelta(microseconds=1)), "upcoming")
        self.assertEqual(coupon_state(coupon, now + timedelta(seconds=1)), "expired")

    def test_haversine_antipodes_and_identical_points_are_finite(self):
        self.assertEqual(haversine_km(23.1, 113.3, 23.1, 113.3), 0)
        self.assertAlmostEqual(haversine_km(0, 0, 0, 180), math.pi * EARTH_RADIUS_KM)
        self.assertAlmostEqual(haversine_km(90, 0, -90, 0), math.pi * EARTH_RADIUS_KM)


if __name__ == "__main__":
    unittest.main()
