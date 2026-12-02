# Implementation contract

Implementation reference for Nearby Deals. The [README](README.md) is the delivery and startup guide. Project root after cloning is `Nearby-Deals/`; use the repository root when working from an extracted ZIP.

## Shared rules

- Vue 3 + Vue Router + Vite; Element Plus for admin; local SVG/Lucide icons. Chinese UI, warm white/coral brand, no remote assets.
- SQLite parameterized SQL, cents as integers, UTC ISO timestamps with timezone. Browser formats timestamps in local time.
- WGS84 coordinates; Haversine earth radius 6371.0088 km; unrounded `distance <= 5`.
- Only active stores participate in matching. Coupons have NO coordinates.
- Coupon types: `amount` (满减) and `discount` (折扣). `discount_percent=85` means pay 85%, displayed 8.5折.
- Coupon and store/product `status`: `active` or `disabled`.
- Default stable local demo identity: `demo-guest`, in localStorage `nearby-consumer-id`; header `X-Consumer-ID`. The wallet supports switching preset or custom demo identities. The UI accepts 3–64 characters and the API accepts 1–80 characters from `[A-Za-z0-9_-]`. This is NOT authentication.
- The location picker distinguishes device geolocation, preset demo locations and custom test coordinates. Only the demo position ID is persisted; device and custom coordinates remain in the current page session.
- The local SVG distance radar is a visualization of coupon-linked stores, not a routing map or the authority for eligibility.
- Nearby list includes current user's already claimed active coupons for visible feedback; normal available cards require remaining stock. Expired/upcoming/disabled offers never appear here. All offers appear in admin.
- Admin is deliberately unauthenticated LOCAL demonstration. Server default bind 127.0.0.1; no deployment scope.
- Successful claimed coupon records cannot be deleted. Referenced stores/products cannot be deleted; disable instead. Existing claims retained when settings change. Clearly document whether edit terms apply to past claims.

## HTTP API (root prefix /api)

Errors: `{detail: "Chinese message"}` with appropriate status, including 403 for an out-of-range claim, 404 for missing resources, 409 for business conflicts, 422 for invalid input and 503 for service/database unavailability. Validation messages are rendered by the frontend.

- `GET /health` → `{status:"ok"}`
- `GET /config` → `{radius_km:5, demo_positions:[{id,name,description,lat,lng}], default_consumer_id:"demo-guest", demo_notice:string}`
- `GET /coupons?lat=...&lng=...&category=...` → `{items: Coupon[], total:number, nearby_store_count:number, radius_km:5}`. `category` omitted or exact Chinese value; sorted nearest first.
- `GET /coupons/{id}?lat=...&lng=...` → Coupon (coords optional together).
- `POST /coupons/{id}/claim` body `{lat,lng}` + consumer header → `{message, coupon:Coupon, claim:{id,consumer_id,claimed_at}}`. Recheck every eligibility rule inside BEGIN IMMEDIATE transaction; atomic stock increment + UNIQUE(coupon_id,consumer_id).
- `GET /me/coupons?lat=...&lng=...` → `{items: Coupon[], total:number}` with `claim_id`, `claimed_at`, `wallet_status` (`valid`, `expired`, `unavailable`, `upcoming`). Coordinates are optional but must be provided together; if provided, store distances are included.
- `GET /admin/overview` → `{coupon_count,active_coupon_count,claim_count,store_count,product_count,active_store_count,active_product_count,recent_claims:Claim[],coupon_states:[{name,value,state}]}`. Real DB counts only.
- `GET /admin/coupons` → `{items: Coupon[],total}`
- `POST /admin/coupons` / `PUT /admin/coupons/{id}` body CouponInput → Coupon
- `PATCH /admin/coupons/{id}/status` body `{status}` → Coupon
- `DELETE /admin/coupons/{id}` → `{message}`; 409 if claimed.
- Identical list/create/update/status/delete endpoints for `/admin/stores` and `/admin/products`; list items include `coupon_count` (number of associated coupons).
- `GET /admin/claims` → `{items:Claim[],total}`
- Reset is CLI only: `python -m backend.app.seed --reset --yes` from repo root. Never reset automatically. Confirmation prompt without --yes.

## Data shapes

StoreInput: `{name,address,lat,lng,status}`. Output adds `id,created_at,updated_at`; consumer detail stores add `distance_km:number|null,is_nearby:boolean`.

ProductInput: `{name,category,price_cents,status}`. Output adds `id,created_at,updated_at`.

CouponInput: `{name,category,type,amount_cents:number|null,discount_percent:number|null,min_spend_cents,stock_total,start_at,end_at,status,description,store_ids:number[],product_ids:number[]}`. Require >=1 store and >=1 product. End > start; positive amount; percent integer 1..99; nonnegative cents; stock integer >=1 and >= claimed_count when editing. Monetary controls convert yuan to cents once.

Coupon output adds `id,created_at,updated_at,claimed_count,remaining_stock,stores:Store[],products:Product[],state,claimed,claim_id,claimed_at,eligible,in_range,reason,nearest_store:Store|null,nearby_store_count`. `state`: `available`, `upcoming`, `expired`, `disabled`, `sold_out`. `nearest_store` has `distance_km`. Missing coords → distance null, eligible false (claim requires location). `reason` a short Chinese explanation.

Claim: `{id,coupon_id,coupon_name,consumer_id,claimed_at}`.

## Frontend modules

- `frontend/src/views/DiscoverView.vue`, `WalletView.vue`, `CouponDetailView.vue`: consumer routes `/`, `/wallet`, `/coupons/:id`.
- `frontend/src/components/ConsumerLayout.vue`, `CouponCard.vue`, `LocationPicker.vue`, `NearbyRadar.vue`, `ToastHost.vue`: reusable consumer interface and local SVG visualization.
- `frontend/src/composables/useLocation.js`, `useToast.js`, `useWalletBadge.js`: shared location, feedback and wallet state.
- `frontend/src/views/admin/`, `components/AdminLayout.vue`, `styles/admin.css`: admin routes `/admin`, `/admin/coupons`, `/admin/stores`, `/admin/products`, `/admin/claims`.
- `frontend/src/router.js` lazy-loads route components. `frontend/src/admin-ui.js` installs Element Plus with the Chinese locale when entering admin routes; admin theme assets are loaded with it.
- `frontend/src/api.js`: JSON request helper, demo consumer identity and API error handling. All API paths are prefixed automatically with `/api`.
- `frontend/src/format.js`: monetary, date, discount and distance formatting, plus a distance calculation helper for visualization. Eligibility is checked by the backend.
- `frontend/src/components/Icon.vue`: shared Lucide SVG icon component. All application assets are served locally.

For current API schemas, start the application and open `/api/docs` or `/api/openapi.json`.
