# Implementation contract

Coordination reference; the README is the delivery guide. Project root is `121test/`.

## Shared rules

- Vue 3 + Vue Router + Vite; Element Plus for admin; local SVG/Lucide icons. Chinese UI, warm white/coral brand, no remote assets.
- SQLite parameterized SQL, cents as integers, UTC ISO timestamps with timezone. Browser formats timestamps in local time.
- WGS84 coordinates; Haversine earth radius 6371.0088 km; unrounded `distance <= 5`.
- Only active stores participate in matching. Coupons have NO coordinates.
- Coupon types: `amount` (满减) and `discount` (折扣). `discount_percent=85` means pay 85%, displayed 8.5折.
- Coupon and store/product `status`: `active` or `disabled`.
- Default stable local demo identity: `demo-guest`, in localStorage `nearby-consumer-id`; header `X-Consumer-ID`. UI must label demo identity. This is NOT authentication.
- Nearby list includes current user's already claimed active coupons for visible feedback; normal available cards require remaining stock. Expired/upcoming/disabled offers never appear here. All offers appear in admin.
- Admin is deliberately unauthenticated LOCAL demonstration. Server default bind 127.0.0.1; no deployment scope.
- Successful claimed coupon records cannot be deleted. Referenced stores/products cannot be deleted; disable instead. Existing claims retained when settings change. Clearly document whether edit terms apply to past claims.

## HTTP API (root prefix /api)

Errors: `{detail: "Chinese message"}` with appropriate 400/404/409/422. Validation lists must be readable in frontend.

- `GET /health` → `{status:"ok"}`
- `GET /config` → `{radius_km:5, demo_positions:[{id,name,description,lat,lng}], default_consumer_id:"demo-guest", demo_notice:string}`
- `GET /coupons?lat=...&lng=...&category=...` → `{items: Coupon[], total:number, nearby_store_count:number, radius_km:5}`. `category` omitted or exact Chinese value; sorted nearest first.
- `GET /coupons/{id}?lat=...&lng=...` → Coupon (coords optional together).
- `POST /coupons/{id}/claim` body `{lat,lng}` + consumer header → `{message, coupon:Coupon, claim:{id,consumer_id,claimed_at}}`. Recheck every eligibility rule inside BEGIN IMMEDIATE transaction; atomic stock increment + UNIQUE(coupon_id,consumer_id).
- `GET /me/coupons` → `{items: Coupon[], total:number}` with `claim_id`, `claimed_at`, `wallet_status` (`valid`, `expired`, `unavailable`, `upcoming`).
- `GET /admin/overview` → `{coupon_count,active_coupon_count,claim_count,store_count,product_count,active_store_count,active_product_count,recent_claims:Claim[],coupon_states:[{name,value}]}`. Real DB counts only.
- `GET /admin/coupons` → `{items: Coupon[],total}`
- `POST /admin/coupons` / `PUT /admin/coupons/{id}` body CouponInput → Coupon
- `PATCH /admin/coupons/{id}/status` body `{status}` → Coupon
- `DELETE /admin/coupons/{id}` → `{message}`; 409 if claimed.
- Identical list/create/update/status/delete endpoints for `/admin/stores` and `/admin/products`.
- `GET /admin/claims` → `{items:Claim[],total}`
- Reset is CLI only: `python -m backend.app.seed --reset --yes` from repo root. Never reset automatically. Confirmation prompt without --yes.

## Data shapes

StoreInput: `{name,address,lat,lng,status}`. Output adds `id,created_at,updated_at`; consumer detail stores add `distance_km:number|null,is_nearby:boolean`.

ProductInput: `{name,category,price_cents,status}`. Output adds `id,created_at,updated_at`.

CouponInput: `{name,category,type,amount_cents:number|null,discount_percent:number|null,min_spend_cents,stock_total,start_at,end_at,status,description,store_ids:number[],product_ids:number[]}`. Require >=1 store and >=1 product. End > start; positive amount; percent integer 1..99; nonnegative cents; stock integer >=1 and >= claimed_count when editing. Monetary controls convert yuan to cents once.

Coupon output adds `id,created_at,updated_at,claimed_count,remaining_stock,stores:Store[],products:Product[],state,claimed,claim_id,claimed_at,eligible,in_range,reason,nearest_store:Store|null,nearby_store_count`. `state`: `available`, `upcoming`, `expired`, `disabled`, `sold_out`. `nearest_store` has `distance_km`. Missing coords → distance null, eligible false (claim requires location). `reason` a short Chinese explanation.

Claim: `{id,coupon_id,coupon_name,consumer_id,claimed_at}`.

## Frontend ownership

Root creates `frontend/package.json`, vite.config.js, index.html, src/main.js, src/App.vue, src/router.js, src/api.js, src/format.js, src/styles/base.css, src/components/Icon.vue.

Consumer agent owns `src/views/DiscoverView.vue`, `WalletView.vue`, `CouponDetailView.vue`, `src/components/ConsumerLayout.vue`, `CouponCard.vue`, `LocationPicker.vue`, `src/composables/useLocation.js`, `src/styles/consumer.css`. Router routes `/`, `/wallet`, `/coupons/:id`. Detail may use real page with polished card/sidebar, not unstyled JSON. Consumer layout imported by each consumer view (avoid global admin styling bleed).

Admin agent owns `src/views/admin/*`, `src/components/AdminLayout.vue`, `src/styles/admin.css`. Routes `/admin` (overview), `/admin/coupons`, `/admin/stores`, `/admin/products`, `/admin/claims`. AdminLayout contains router-view; root router nests admin views. Use Element Plus registered globally. Root shared helpers:

`import { api, consumerId } from '../api'` (`api(path,{method,body})`, root API prefix automatic, JSON auto, header automatic; throws Error with Chinese detail). `import { money, discount, dateTime, dateOnly, distance, couponValue, couponThreshold } from '../format'`. `money(cents)` returns yuan number text without currency; `discount(percent)` returns '8.5折'; distance returns '350 m' or '1.2 km'; couponValue returns '20' or '8.5'; couponThreshold returns '满50元可用'.

`Icon.vue`: `<Icon name="map-pin" :size="20" />`; name supports map-pin, compass, ticket, wallet, store, package, chart, chevron-right, chevron-down, arrow-left, arrow-up-right, plus, search, refresh, check, close, location, coffee, utensils, shopping-bag, sparkles, clock, shield, alert-circle, settings, logout, menu, copy, edit, trash, filter, leaf, gift, info.

Root handles dependency installation/build, scripts, README, browser integration checks, GitHub publication. Other agents do not mutate these root-owned files or publish to GitHub.
