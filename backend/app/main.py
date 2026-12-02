"""Local-only demonstration application: REST API and built Vue SPA."""
from contextlib import asynccontextmanager
from pathlib import Path
import re
import sqlite3

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

from .db import Database
from .schemas import CouponInput, Position, ProductInput, StatusInput, StoreInput
from .seed import DEMO_NOTICE, DEMO_POSITIONS, seed_if_needed
from . import service
from .api_docs import render_api_docs

DIST_PATH = Path(__file__).resolve().parents[2] / "frontend" / "dist"
# main.py → app → backend → repository, hence parents[2].


def get_consumer(x_consumer_id: str = Header(default="demo-guest")):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", x_consumer_id):
        raise HTTPException(422, "演示用户标识只能包含 1–80 位字母、数字、下划线或连字符")
    return x_consumer_id


def optional_position(
    lat: float | None = Query(None, ge=-90, le=90, allow_inf_nan=False),
    lng: float | None = Query(None, ge=-180, le=180, allow_inf_nan=False),
):
    if (lat is None) != (lng is None):
        raise HTTPException(422, "纬度与经度必须同时提供")
    return (lat, lng) if lat is not None else None


def create_app(db_path=None, seed_data=True):
    db = Database(db_path)

    @asynccontextmanager
    async def lifespan(application):
        db.initialize()
        if seed_data:
            seed_if_needed(db)
        yield

    app = FastAPI(
        title="邻惠 Nearby Deals API", version="1.0.0", lifespan=lifespan,
        description="虚构演示数据。仅用于本地招聘测试，后台未接入身份认证。",
        docs_url=None, redoc_url=None, openapi_url="/api/openapi.json",
    )
    app.state.db = db

    @app.get("/api/docs", response_class=HTMLResponse, include_in_schema=False)
    def api_documentation():
        # Default Swagger UI uses a CDN. This local reference works fully offline.
        return render_api_docs(app.openapi())

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request, exc):
        # Avoid echoing user-supplied coordinates or request data in errors.
        labels = {"lat": "纬度", "lng": "经度", "name": "名称", "category": "分类", "price_cents": "价格（分）",
                  "amount_cents": "优惠金额（分）", "discount_percent": "折扣比例", "min_spend_cents": "使用门槛",
                  "stock_total": "总库存", "start_at": "开始时间", "end_at": "结束时间", "store_ids": "适用门店",
                  "product_ids": "适用商品", "address": "地址", "status": "状态", "type": "优惠类型", "description": "使用说明"}
        descriptions = []
        for error in exc.errors():
            field = next((str(part) for part in error["loc"] if part not in {"body", "query", "path", "header"}), "表单")
            label = labels.get(field, field)
            error_type = error["type"]
            if error_type == "missing":
                text = "不能为空"
            elif error_type in {"greater_than_equal", "greater_than", "less_than_equal", "less_than", "finite_number"}:
                text = "超出允许范围或不是有限数值"
            elif error_type in {"int_type", "int_parsing", "float_parsing", "float_type"}:
                text = "格式不正确，请输入有效数字（金钱以整数分提交）"
            elif error_type in {"too_short", "string_too_short"}:
                text = "不能为空，请至少选择一项或填写内容"
            elif error_type in {"too_long", "string_too_long"}:
                text = "内容过长或选择项过多"
            elif error_type == "extra_forbidden":
                text = "是不支持的字段"
            elif error_type == "value_error":
                text = error["msg"].removeprefix("Value error, ")
            elif error_type == "literal_error":
                text = "选项无效"
            else:
                text = "格式不正确，请检查输入"
            descriptions.append(f"{label}：{text}")
        return JSONResponse(status_code=422, content={"detail": "；".join(dict.fromkeys(descriptions))})

    @app.exception_handler(sqlite3.IntegrityError)
    async def constraint_error(_request, _exc):
        return JSONResponse(status_code=409, content={"detail": "数据关联或唯一约束冲突，请刷新后重试"})

    @app.exception_handler(sqlite3.OperationalError)
    async def database_error(_request, _exc):
        return JSONResponse(status_code=503, content={"detail": "数据库暂时不可用，请稍后重试并检查本地数据库权限"})

    @app.get("/api/health")
    def health():
        with db.transaction() as conn:
            conn.execute("SELECT 1").fetchone()
        return {"status": "ok"}

    @app.get("/api/config")
    def config():
        return {"radius_km": 5, "demo_positions": DEMO_POSITIONS, "default_consumer_id": "demo-guest", "demo_notice": DEMO_NOTICE}

    @app.get("/api/coupons")
    def list_nearby(
        lat: float = Query(..., ge=-90, le=90, allow_inf_nan=False),
        lng: float = Query(..., ge=-180, le=180, allow_inf_nan=False),
        category: str | None = Query(None, max_length=40),
        consumer_id: str = Depends(get_consumer),
    ):
        with db.transaction() as conn:
            return service.nearby_coupons(conn, lat, lng, consumer_id, category)

    @app.get("/api/coupons/{coupon_id}")
    def detail(coupon_id: int, position=Depends(optional_position), consumer_id: str = Depends(get_consumer)):
        with db.transaction() as conn:
            return service.serialize_coupon(conn, service.row_or_404(conn, "coupons", coupon_id), consumer_id, position)

    @app.post("/api/coupons/{coupon_id}/claim", status_code=201)
    def claim(coupon_id: int, data: Position, consumer_id: str = Depends(get_consumer)):
        with db.transaction(write=True) as conn:
            return service.claim_coupon(conn, coupon_id, consumer_id, (data.lat, data.lng))

    @app.get("/api/me/coupons")
    def my_coupons(position=Depends(optional_position), consumer_id: str = Depends(get_consumer)):
        with db.transaction() as conn:
            return service.wallet(conn, consumer_id, position)

    @app.get("/api/admin/overview")
    def admin_overview():
        with db.transaction() as conn:
            return service.overview(conn)

    @app.get("/api/admin/coupons")
    def admin_coupons():
        with db.transaction() as conn:
            rows = conn.execute("SELECT * FROM coupons ORDER BY id DESC").fetchall()
            items = [service.serialize_coupon(conn, row) for row in rows]
            return {"items": items, "total": len(items)}

    @app.post("/api/admin/coupons", status_code=201)
    def create_coupon(data: CouponInput):
        with db.transaction(write=True) as conn:
            return service.save_coupon(conn, data)

    @app.put("/api/admin/coupons/{coupon_id}")
    def update_coupon(coupon_id: int, data: CouponInput):
        with db.transaction(write=True) as conn:
            return service.save_coupon(conn, data, coupon_id)

    @app.patch("/api/admin/coupons/{coupon_id}/status")
    def coupon_status(coupon_id: int, data: StatusInput):
        with db.transaction(write=True) as conn:
            return service.set_status(conn, "coupons", coupon_id, data.status)

    @app.delete("/api/admin/coupons/{coupon_id}")
    def remove_coupon(coupon_id: int):
        with db.transaction(write=True) as conn:
            return service.delete_entity(conn, "coupons", coupon_id)

    @app.get("/api/admin/stores")
    def list_stores():
        with db.transaction() as conn:
            items = [dict(row) for row in conn.execute(
                "SELECT s.*, (SELECT COUNT(*) FROM coupon_stores cs WHERE cs.store_id = s.id) AS coupon_count FROM stores s ORDER BY s.id"
            )]
            return {"items": items, "total": len(items)}

    @app.post("/api/admin/stores", status_code=201)
    def create_store(data: StoreInput):
        with db.transaction(write=True) as conn:
            return service.save_entity(conn, "stores", data)

    @app.put("/api/admin/stores/{item_id}")
    def update_store(item_id: int, data: StoreInput):
        with db.transaction(write=True) as conn:
            return service.save_entity(conn, "stores", data, item_id)

    @app.patch("/api/admin/stores/{item_id}/status")
    def store_status(item_id: int, data: StatusInput):
        with db.transaction(write=True) as conn:
            return service.set_status(conn, "stores", item_id, data.status)

    @app.delete("/api/admin/stores/{item_id}")
    def remove_store(item_id: int):
        with db.transaction(write=True) as conn:
            return service.delete_entity(conn, "stores", item_id)

    @app.get("/api/admin/products")
    def list_products():
        with db.transaction() as conn:
            items = [dict(row) for row in conn.execute(
                "SELECT p.*, (SELECT COUNT(*) FROM coupon_products cp WHERE cp.product_id = p.id) AS coupon_count FROM products p ORDER BY p.id"
            )]
            return {"items": items, "total": len(items)}

    @app.post("/api/admin/products", status_code=201)
    def create_product(data: ProductInput):
        with db.transaction(write=True) as conn:
            return service.save_entity(conn, "products", data)

    @app.put("/api/admin/products/{item_id}")
    def update_product(item_id: int, data: ProductInput):
        with db.transaction(write=True) as conn:
            return service.save_entity(conn, "products", data, item_id)

    @app.patch("/api/admin/products/{item_id}/status")
    def product_status(item_id: int, data: StatusInput):
        with db.transaction(write=True) as conn:
            return service.set_status(conn, "products", item_id, data.status)

    @app.delete("/api/admin/products/{item_id}")
    def remove_product(item_id: int):
        with db.transaction(write=True) as conn:
            return service.delete_entity(conn, "products", item_id)

    @app.get("/api/admin/claims")
    def admin_claims():
        with db.transaction() as conn:
            items = service.list_claims(conn)
            return {"items": items, "total": len(items)}

    @app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], include_in_schema=False)
    def api_not_found(path: str):
        raise HTTPException(404, "API 路径不存在")

    @app.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str):
        if not DIST_PATH.is_dir():
            return JSONResponse(status_code=503, content={"detail": "前端尚未构建。请在 frontend 目录执行 npm ci && npm run build，然后刷新页面。API 文档：/api/docs"})
        candidate = (DIST_PATH / path).resolve()
        if not candidate.is_relative_to(DIST_PATH.resolve()):
            raise HTTPException(404, "资源不存在")
        if candidate.is_file():
            return FileResponse(candidate)
        if path.startswith("assets/") or Path(path).suffix:
            raise HTTPException(404, "静态资源不存在")
        index = DIST_PATH / "index.html"
        if not index.is_file():
            raise HTTPException(503, "前端构建不完整，请重新执行 npm run build")
        return FileResponse(index, headers={"Cache-Control": "no-cache"})

    return app


app = create_app()
