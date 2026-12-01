"""Idempotent fictional demonstration data; an explicit CLI can reset it."""
import argparse
from datetime import timedelta

from .db import Database
from .service import timestamp, utc_now

DEMO_POSITIONS = [
    {"id": "center", "name": "晴川商业中心", "description": "商业中心 · 多家门店与丰富优惠", "lat": 23.1291, "lng": 113.3270},
    {"id": "riverside", "name": "南岸江畔街区", "description": "其他区域 · 发现另一组门店与优惠", "lat": 23.1050, "lng": 113.2600},
    {"id": "quiet", "name": "远郊无券区域", "description": "无匹配场景 · 体验真实空状态", "lat": 24.2000, "lng": 114.4000},
]
DEMO_NOTICE = "所有门店、商品和优惠均为虚构测试数据；坐标仅用于验证地理位置匹配。"


def seed_if_needed(db):
    with db.transaction(write=True) as conn:
        if conn.execute("SELECT value FROM app_meta WHERE key = 'seed_version'").fetchone():
            return False
        existing = sum(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("stores", "products", "coupons"))
        if existing:
            # Existing custom/imported data must never be overwritten on startup.
            conn.execute("INSERT INTO app_meta(key, value) VALUES('seed_version', 'existing-data-preserved')")
            return False
        _insert_demo(conn)
        return True


def _insert_demo(conn):
    now = utc_now()
    created = timestamp(now)
    stores = [
        ("日日咖啡 · 晴川店", "晴川路 18 号一层（虚构）", 23.1301, 113.3260, "active"),
        ("日日咖啡 · 花园店", "花园东路 36 号（虚构）", 23.1410, 113.3350, "active"),
        ("木禾烘焙 · 街角店", "晴川南街 9 号（虚构）", 23.1262, 113.3298, "active"),
        ("青柠小馆 · 晴川店", "云杉路 52 号二层（虚构）", 23.1360, 113.3200, "active"),
        ("拾光书屋 · 城南店", "文艺南路 21 号（虚构）", 23.1160, 113.3380, "active"),
        ("日常生活 · 花园店", "北岸花园路 88 号（虚构）", 23.1580, 113.3460, "active"),
        ("日日咖啡 · 江畔店", "南岸滨江街 12 号（虚构）", 23.1060, 113.2610, "active"),
        ("绿野轻食 · 江畔店", "南岸绿道 6 号（虚构）", 23.1030, 113.2550, "active"),
        ("南岸花房 · 江畔店", "江畔花街 33 号（虚构）", 23.1100, 113.2680, "active"),
        ("周末工坊 · 远郊店", "山间创意园 B2 栋（虚构）", 23.2300, 113.4500, "active"),
        ("木禾烘焙 · 暂停营业店", "晴川路 66 号（虚构）", 23.1310, 113.3290, "disabled"),
        ("日日咖啡 · 城市北店", "北城路 81 号（虚构）", 23.1900, 113.3400, "active"),
    ]
    for values in stores:
        conn.execute("INSERT INTO stores(name,address,lat,lng,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?)", (*values, created, created))
    products = [
        ("经典拿铁", "咖啡茶饮", 2800), ("橙香美式", "咖啡茶饮", 2600), ("桂花燕麦拿铁", "咖啡茶饮", 3200),
        ("黄油可颂", "餐饮美食", 1800), ("海盐芝士贝果", "餐饮美食", 2200), ("草莓小蛋糕", "餐饮美食", 3600),
        ("香草烤鸡双人套餐", "餐饮美食", 13800), ("青柠气泡水", "咖啡茶饮", 1800),
        ("城市漫步随笔集", "生活零售", 4800), ("方格手账本", "生活零售", 3200),
        ("原棉帆布袋", "生活零售", 3900), ("便携保温杯", "生活零售", 8900),
        ("牛油果鸡胸能量碗", "餐饮美食", 4500), ("时蔬藜麦沙拉", "餐饮美食", 3800),
        ("当季混色花束", "生活零售", 12900), ("手作陶艺体验课", "休闲体验", 16800),
    ]
    for name, category, price in products:
        conn.execute("INSERT INTO products(name,category,price_cents,status,created_at,updated_at) VALUES(?,?,?,'active',?,?)", (name, category, price, created, created))

    # name, category, kind, value, threshold, total, store IDs, product IDs, special state
    coupons = [
        ("早安咖啡，开启好心情", "咖啡茶饮", "amount", 1000, 3000, 200, [1, 2, 7, 12], [1, 2, 3], "normal"),
        ("把下午留给木禾烘焙", "餐饮美食", "discount", 80, 0, 120, [3], [4, 5, 6], "normal"),
        ("青柠小馆 · 双人慢食", "餐饮美食", "amount", 3000, 10000, 100, [4], [7, 8], "normal"),
        ("一本书，一杯咖啡", "生活零售", "amount", 1500, 5000, 90, [5, 1], [1, 9, 10], "normal"),
        ("日常生活 · 小物心选", "生活零售", "discount", 90, 0, 160, [6], [11, 12], "normal"),
        ("江畔轻食，今天吃点绿", "餐饮美食", "amount", 1200, 4500, 80, [8], [13, 14], "normal"),
        ("送自己一束当季鲜花", "生活零售", "discount", 85, 6000, 50, [9], [15], "normal"),
        ("周末工坊 · 手作时光", "休闲体验", "amount", 2500, 9900, 30, [10], [16], "normal"),
        ("老朋友见面礼", "餐饮美食", "amount", 500, 2000, 100, [1, 3, 4], [1, 4, 8], "claimed"),
        ("夏日告别 · 限定回忆券", "咖啡茶饮", "amount", 800, 2500, 40, [2], [2, 3], "expired"),
        ("工作日加油 · 咖啡九折", "咖啡茶饮", "discount", 90, 0, 60, [1, 2], [1, 2], "disabled"),
        ("新品尝鲜 · 即将开领", "餐饮美食", "amount", 1500, 4000, 60, [3], [4, 5, 6], "upcoming"),
        ("限量咖啡 · 已领完示例", "咖啡茶饮", "discount", 66, 0, 2, [1], [1, 3], "sold_out"),
        ("深焙特调 · 无门槛立减", "咖啡茶饮", "amount", 800, 0, 100, [1, 2], [1, 3], "normal"),
        ("暂停营业门店专享券", "餐饮美食", "amount", 600, 2500, 20, [11], [4, 5], "normal"),
    ]
    for name, category, kind, value, minimum, total, store_ids, product_ids, mode in coupons:
        start, end = now - timedelta(days=1), now + timedelta(days=30)
        if mode == "expired":
            start, end = now - timedelta(days=20), now - timedelta(days=2)
        elif mode == "upcoming":
            start, end = now + timedelta(days=3), now + timedelta(days=33)
        description = "适用于券详情列出的商品与门店；每位演示用户限领 1 张。到店使用时以商品标价计算优惠，不与其他优惠叠加。本项目不提供支付或核销功能。所有数据均为虚构测试数据。"
        if mode == "normal" and len(store_ids) > 1:
            description += " 同一张券在多家门店适用；附近列表按最近营业门店排序，不会重复展示。"
        claimed_count = 2 if mode == "sold_out" else 1 if mode in {"claimed", "expired"} else 0
        cursor = conn.execute("""INSERT INTO coupons(name,category,type,amount_cents,discount_percent,min_spend_cents,
            stock_total,claimed_count,start_at,end_at,status,description,created_at,updated_at)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            name, category, kind, value if kind == "amount" else None, value if kind == "discount" else None,
            minimum, total, claimed_count, timestamp(start), timestamp(end),
            "disabled" if mode == "disabled" else "active", description, created, created,
        ))
        coupon_id = cursor.lastrowid
        conn.executemany("INSERT INTO coupon_stores(coupon_id,store_id) VALUES(?,?)", [(coupon_id, i) for i in store_ids])
        conn.executemany("INSERT INTO coupon_products(coupon_id,product_id) VALUES(?,?)", [(coupon_id, i) for i in product_ids])
        if mode in {"claimed", "expired"}:
            claim_time = now - timedelta(days=10) if mode == "expired" else now - timedelta(hours=2)
            conn.execute("INSERT INTO coupon_claims(coupon_id,consumer_id,claimed_at) VALUES(?,'demo-guest',?)", (coupon_id, timestamp(claim_time)))
        elif mode == "sold_out":
            for number in (1, 2):
                conn.execute("INSERT INTO coupon_claims(coupon_id,consumer_id,claimed_at) VALUES(?,?,?)", (coupon_id, f"demo-neighbor-{number}", timestamp(now - timedelta(hours=number))))
    conn.execute("INSERT INTO app_meta(key,value) VALUES('seed_version','1')")
    conn.execute("INSERT INTO app_meta(key,value) VALUES('seeded_at',?)", (created,))


def reset_demo(db):
    """Explicitly destructive operation; invoked by the opt-in CLI, never the API."""
    with db.transaction(write=True) as conn:
        for table in ("coupon_claims", "coupon_stores", "coupon_products", "coupons", "stores", "products", "app_meta"):
            conn.execute(f"DELETE FROM {table}")
        conn.execute("DELETE FROM sqlite_sequence WHERE name IN ('coupon_claims','coupons','stores','products')")
        _insert_demo(conn)


def main():
    parser = argparse.ArgumentParser(description="初始化或明确重置邻惠虚构演示数据")
    parser.add_argument("--reset", action="store_true", help="清空当前门店、商品、优惠券及领取记录，恢复演示数据")
    parser.add_argument("--yes", action="store_true", help="确认重置，不再交互询问")
    parser.add_argument("--db", help="自定义 SQLite 数据库路径；也可设置 NEARBY_DB_PATH")
    args = parser.parse_args()
    db = Database(args.db)
    if args.reset and not args.yes:
        print(f"将清空 {db.path} 中的演示操作与领取记录。请先关闭运行中的应用。")
        if input("输入 RESET 确认：").strip() != "RESET":
            print("已取消，未修改数据。")
            return
    db.initialize()
    if args.reset:
        reset_demo(db)
        print(f"演示数据已重置：{db.path}")
    else:
        inserted = seed_if_needed(db)
        print(f"{'演示数据已初始化' if inserted else '已保留现有数据，未重复插入'}：{db.path}")


if __name__ == "__main__":
    main()
