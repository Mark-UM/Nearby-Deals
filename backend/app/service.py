"""Business rules shared by consumer, wallet and admin APIs."""
from datetime import datetime, timezone
import sqlite3

from fastapi import HTTPException

from .geo import RADIUS_KM, haversine_km, within_radius


def utc_now():
    return datetime.now(timezone.utc)


def timestamp(value=None):
    return (value or utc_now()).astimezone(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def coupon_state(coupon, now=None):
    now_text = timestamp(now)
    if coupon["status"] != "active":
        return "disabled"
    if coupon["end_at"] <= now_text:
        return "expired"
    if coupon["start_at"] > now_text:
        return "upcoming"
    if coupon["claimed_count"] >= coupon["stock_total"]:
        return "sold_out"
    return "available"


STATE_REASONS = {
    "disabled": "优惠券已停用",
    "expired": "优惠券已过期",
    "upcoming": "优惠券尚未生效",
    "sold_out": "优惠券已领完",
}


def row_or_404(conn, table, item_id):
    if table not in {"coupons", "stores", "products"}:
        raise ValueError("Unsupported table")
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (item_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "记录不存在或已被删除")
    return dict(row)


def serialize_coupon(conn, coupon, consumer_id="demo-guest", position=None, now=None):
    item = dict(coupon)
    now = now or utc_now()
    stores = [dict(row) for row in conn.execute(
        "SELECT s.* FROM stores s JOIN coupon_stores cs ON cs.store_id = s.id WHERE cs.coupon_id = ? ORDER BY s.id",
        (item["id"],),
    )]
    for store in stores:
        d = haversine_km(position[0], position[1], store["lat"], store["lng"]) if position is not None else None
        store["distance_km"] = d
        store["is_nearby"] = d is not None and store["status"] == "active" and within_radius(d)
    products = [dict(row) for row in conn.execute(
        "SELECT p.* FROM products p JOIN coupon_products cp ON cp.product_id = p.id WHERE cp.coupon_id = ? ORDER BY p.id",
        (item["id"],),
    )]
    claim = conn.execute(
        "SELECT id, claimed_at FROM coupon_claims WHERE coupon_id = ? AND consumer_id = ?",
        (item["id"], consumer_id),
    ).fetchone()
    active_with_distance = [s for s in stores if s["status"] == "active" and s["distance_km"] is not None]
    nearby = [s for s in stores if s["is_nearby"]]
    state = coupon_state(item, now)
    if claim:
        reason = "已领取，可在我的券包查看"
    elif state != "available":
        reason = STATE_REASONS[state]
    elif position is None:
        reason = "请先选择演示位置或授权真实定位"
    elif not nearby:
        reason = "当前位置 5 km 内没有适用的营业门店"
    else:
        reason = "可领取"
    item.update({
        "stores": stores,
        "products": products,
        "store_ids": [s["id"] for s in stores],
        "product_ids": [p["id"] for p in products],
        "remaining_stock": max(0, item["stock_total"] - item["claimed_count"]),
        "state": state,
        "claimed": claim is not None,
        "claim_id": claim["id"] if claim else None,
        "claimed_at": claim["claimed_at"] if claim else None,
        "eligible": claim is None and state == "available" and bool(nearby),
        "in_range": bool(nearby),
        "reason": reason,
        "nearest_store": min(active_with_distance, key=lambda s: s["distance_km"]) if active_with_distance else None,
        "nearby_store_count": len(nearby),
    })
    return item


def nearby_coupons(conn, lat, lng, consumer_id, category=None):
    position = (lat, lng)
    now = utc_now()
    nearby_ids = [row["id"] for row in conn.execute("SELECT id, lat, lng FROM stores WHERE status = 'active'")
                  if within_radius(haversine_km(lat, lng, row["lat"], row["lng"]))]
    result = {"items": [], "total": 0, "nearby_store_count": len(nearby_ids), "radius_km": RADIUS_KM}
    if not nearby_ids:
        return result
    placeholders = ",".join("?" for _ in nearby_ids)
    sql = f"""SELECT c.* FROM coupons c
        WHERE c.status = 'active' AND c.start_at <= ? AND c.end_at > ?
        AND EXISTS(SELECT 1 FROM coupon_stores cs WHERE cs.coupon_id = c.id AND cs.store_id IN ({placeholders}))
        AND (c.claimed_count < c.stock_total OR EXISTS(
            SELECT 1 FROM coupon_claims cc WHERE cc.coupon_id = c.id AND cc.consumer_id = ?))"""
    params = [timestamp(now), timestamp(now), *nearby_ids, consumer_id]
    if category:
        sql += " AND c.category = ?"
        params.append(category)
    items = [serialize_coupon(conn, row, consumer_id, position, now) for row in conn.execute(sql, params)]
    items.sort(key=lambda c: (c["nearest_store"]["distance_km"], c["id"]))
    result.update(items=items, total=len(items))
    return result


def claim_coupon(conn, coupon_id, consumer_id, position):
    # Caller has acquired BEGIN IMMEDIATE. Reads and both writes are one transaction.
    now = utc_now()
    coupon = serialize_coupon(conn, row_or_404(conn, "coupons", coupon_id), consumer_id, position, now)
    if coupon["claimed"]:
        raise HTTPException(409, "你已经领取过这张优惠券，请在我的券包查看")
    if coupon["state"] != "available":
        raise HTTPException(409, STATE_REASONS[coupon["state"]])
    if not coupon["in_range"]:
        raise HTTPException(403, "当前位置距离所有可用门店均超过 5 km，无法领取")
    now_text = timestamp(now)
    changed = conn.execute(
        "UPDATE coupons SET claimed_count = claimed_count + 1, updated_at = ? WHERE id = ? AND claimed_count < stock_total",
        (now_text, coupon_id),
    )
    if changed.rowcount != 1:
        raise HTTPException(409, "优惠券已领完")
    try:
        cursor = conn.execute(
            "INSERT INTO coupon_claims(coupon_id, consumer_id, claimed_at) VALUES(?, ?, ?)",
            (coupon_id, consumer_id, now_text),
        )
    except sqlite3.IntegrityError as exc:
        # Rolling back the enclosing transaction also restores the stock count.
        raise HTTPException(409, "你已经领取过这张优惠券") from exc
    return {
        "message": "领取成功，已放入我的券包",
        "coupon": serialize_coupon(conn, row_or_404(conn, "coupons", coupon_id), consumer_id, position, now),
        "claim": {"id": cursor.lastrowid, "consumer_id": consumer_id, "claimed_at": now_text},
    }


def wallet(conn, consumer_id, position=None):
    now = utc_now()
    rows = conn.execute(
        "SELECT c.* FROM coupons c JOIN coupon_claims cc ON cc.coupon_id = c.id WHERE cc.consumer_id = ? ORDER BY cc.claimed_at DESC, cc.id DESC",
        (consumer_id,),
    ).fetchall()
    items = [serialize_coupon(conn, row, consumer_id, position=position, now=now) for row in rows]
    for item in items:
        # Inventory does not invalidate a coupon that was already obtained.
        if item["end_at"] <= timestamp(now):
            status = "expired"
        elif item["status"] != "active" or not any(s["status"] == "active" for s in item["stores"]):
            status = "unavailable"
        elif item["start_at"] > timestamp(now):
            status = "upcoming"
        else:
            status = "valid"
        item["wallet_status"] = status
    return {"items": items, "total": len(items)}


def list_claims(conn, limit=None):
    sql = """SELECT cc.id, cc.coupon_id, c.name AS coupon_name, cc.consumer_id, cc.claimed_at
        FROM coupon_claims cc JOIN coupons c ON c.id = cc.coupon_id ORDER BY cc.claimed_at DESC, cc.id DESC"""
    params = ()
    if limit is not None:
        sql += " LIMIT ?"
        params = (limit,)
    return [dict(row) for row in conn.execute(sql, params)]


def overview(conn):
    coupons = [dict(row) for row in conn.execute("SELECT * FROM coupons")]
    now = utc_now()
    states = {key: 0 for key in ["available", "upcoming", "expired", "disabled", "sold_out"]}
    for item in coupons:
        states[coupon_state(item, now)] += 1
    labels = {"available": "有效", "upcoming": "未开始", "expired": "已过期", "disabled": "已停用", "sold_out": "已领完"}
    return {
        "coupon_count": len(coupons),
        "active_coupon_count": states["available"],
        "claim_count": conn.execute("SELECT COUNT(*) FROM coupon_claims").fetchone()[0],
        "store_count": conn.execute("SELECT COUNT(*) FROM stores").fetchone()[0],
        "product_count": conn.execute("SELECT COUNT(*) FROM products").fetchone()[0],
        "active_store_count": conn.execute("SELECT COUNT(*) FROM stores WHERE status = 'active'").fetchone()[0],
        "active_product_count": conn.execute("SELECT COUNT(*) FROM products WHERE status = 'active'").fetchone()[0],
        "recent_claims": list_claims(conn, 6),
        "coupon_states": [{"name": labels[key], "value": value, "state": key} for key, value in states.items()],
    }


def _validate_associations(conn, table, ids):
    placeholders = ",".join("?" for _ in ids)
    count = conn.execute(f"SELECT COUNT(*) FROM {table} WHERE id IN ({placeholders})", ids).fetchone()[0]
    if count != len(ids):
        raise HTTPException(422, "适用门店不存在，请刷新后重试" if table == "stores" else "适用商品不存在，请刷新后重试")


def save_coupon(conn, data, coupon_id=None):
    values = data.model_dump()
    store_ids, product_ids = values.pop("store_ids"), values.pop("product_ids")
    _validate_associations(conn, "stores", store_ids)
    _validate_associations(conn, "products", product_ids)
    values["start_at"] = timestamp(values["start_at"])
    values["end_at"] = timestamp(values["end_at"])
    now = timestamp()
    values["updated_at"] = now
    if coupon_id is not None:
        old = row_or_404(conn, "coupons", coupon_id)
        if values["stock_total"] < old["claimed_count"]:
            raise HTTPException(422, f"总库存不能少于已领取数量（{old['claimed_count']}）")
        assignments = ", ".join(f"{key} = ?" for key in values)
        conn.execute(f"UPDATE coupons SET {assignments} WHERE id = ?", [*values.values(), coupon_id])
        conn.execute("DELETE FROM coupon_stores WHERE coupon_id = ?", (coupon_id,))
        conn.execute("DELETE FROM coupon_products WHERE coupon_id = ?", (coupon_id,))
    else:
        values["created_at"] = now
        columns = ", ".join(values)
        cursor = conn.execute(f"INSERT INTO coupons({columns}) VALUES ({','.join('?' for _ in values)})", list(values.values()))
        coupon_id = cursor.lastrowid
    conn.executemany("INSERT INTO coupon_stores(coupon_id, store_id) VALUES(?, ?)", [(coupon_id, i) for i in store_ids])
    conn.executemany("INSERT INTO coupon_products(coupon_id, product_id) VALUES(?, ?)", [(coupon_id, i) for i in product_ids])
    return serialize_coupon(conn, row_or_404(conn, "coupons", coupon_id))


def save_entity(conn, table, data, item_id=None):
    if table not in {"stores", "products"}:
        raise ValueError("Unsupported table")
    values = data.model_dump()
    now = timestamp()
    values["updated_at"] = now
    if item_id is not None:
        row_or_404(conn, table, item_id)
        assignments = ", ".join(f"{key} = ?" for key in values)
        conn.execute(f"UPDATE {table} SET {assignments} WHERE id = ?", [*values.values(), item_id])
    else:
        values["created_at"] = now
        cursor = conn.execute(f"INSERT INTO {table}({','.join(values)}) VALUES({','.join('?' for _ in values)})", list(values.values()))
        item_id = cursor.lastrowid
    return row_or_404(conn, table, item_id)


def set_status(conn, table, item_id, status):
    row_or_404(conn, table, item_id)
    conn.execute(f"UPDATE {table} SET status = ?, updated_at = ? WHERE id = ?", (status, timestamp(), item_id))
    row = row_or_404(conn, table, item_id)
    return serialize_coupon(conn, row) if table == "coupons" else row


def delete_entity(conn, table, item_id):
    row_or_404(conn, table, item_id)
    if table == "coupons":
        count = conn.execute("SELECT COUNT(*) FROM coupon_claims WHERE coupon_id = ?", (item_id,)).fetchone()[0]
        message = "这张优惠券已有领取记录，不能删除。请使用停用功能保留历史。"
    elif table == "stores":
        count = conn.execute("SELECT COUNT(*) FROM coupon_stores WHERE store_id = ?", (item_id,)).fetchone()[0]
        message = "这家门店已关联优惠券，不能删除。可停用门店，或先解除关联。"
    else:
        count = conn.execute("SELECT COUNT(*) FROM coupon_products WHERE product_id = ?", (item_id,)).fetchone()[0]
        message = "这个商品已关联优惠券，不能删除。可停用商品，或先解除关联。"
    if count:
        raise HTTPException(409, message)
    conn.execute(f"DELETE FROM {table} WHERE id = ?", (item_id,))
    return {"message": "删除成功"}
