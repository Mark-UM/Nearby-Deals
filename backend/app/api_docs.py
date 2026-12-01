"""Small, completely offline API reference generated from FastAPI's OpenAPI schema."""
import html
import json


def render_api_docs(schema):
    endpoints = []
    for path, methods in schema.get("paths", {}).items():
        for method, operation in methods.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            payload = html.escape(json.dumps(operation, ensure_ascii=False, indent=2))
            endpoints.append(
                f'<details><summary><b class="{method}">{method.upper()}</b>'
                f'<code>{html.escape(path)}</code><span>{html.escape(operation.get("summary", ""))}</span></summary>'
                f'<pre>{payload}</pre></details>'
            )
    models = html.escape(json.dumps(schema.get("components", {}).get("schemas", {}), ensure_ascii=False, indent=2))
    return '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>本地 API 文档 · 邻惠</title>
<link rel="icon" href="/favicon.svg"><style>
*{box-sizing:border-box}body{margin:0;background:#f7f7f2;color:#263631;font:14px/1.7 system-ui,"Microsoft YaHei",sans-serif}
main{max-width:1080px;padding:40px 22px;margin:auto}h1{font-size:30px;margin:16px 0}a{color:#c44d31}nav{display:flex;gap:22px}
.note{background:#fff0e8;border:1px solid #f2d4c8;border-radius:12px;padding:18px;margin:24px 0}h2{margin-top:32px}
details{border:1px solid #e2e6df;border-radius:8px;margin:10px 0;background:white;overflow:hidden}summary{padding:14px;cursor:pointer;display:flex;align-items:center;gap:15px;flex-wrap:wrap}summary>span{color:#718077;font-size:12px;margin-left:auto}
b{font-size:11px;letter-spacing:.5px;width:58px;padding:3px 7px;text-align:center;border-radius:5px;background:#edf3ec;color:#416d51}b.post{background:#fff0e8;color:#c44d31}b.delete{background:#ffecec;color:#a84c4c}
pre{overflow:auto;padding:20px;margin:0;background:#f8faf7;border-top:1px solid #e8e9e2;font:12px/1.7 ui-monospace,Consolas,monospace}code{font-family:ui-monospace,Consolas,monospace;overflow-wrap:anywhere}li{margin:6px 0}
@media(max-width:640px){main{padding:24px 14px}summary{gap:9px}summary>span{width:100%;margin-left:67px}h1{font-size:25px}}
</style></head><body><main><nav><a href="/">返回消费者端</a><a href="/admin">商家工作台</a><a href="/api/openapi.json">OpenAPI JSON</a></nav>
<h1>邻惠 · 本地 API 文档</h1><p>此文档从实际接口生成。展开接口查看参数、请求体及响应结构；全部资源由本地服务提供。</p>
<div class="note"><strong>调用约定</strong><ul><li>请求前缀 <code>/api</code>；写入请求使用 <code>Content-Type: application/json</code>。</li>
<li>演示消费者请求头 <code>X-Consumer-ID: demo-guest</code>，不是登录认证。管理接口仅供本地演示。</li>
<li>金额为整数分；<code>discount_percent: 85</code> 表示支付原价 85%（8.5 折）；时间必须包含时区。</li>
<li>示例：<a href="/api/coupons?lat=23.1291&amp;lng=113.3270">查询商业中心 5 km 内的优惠券</a>。领取接口会在事务内重新检查位置、有效期、库存与重复领取。</li></ul></div>
<h2>接口</h2>''' + "".join(endpoints) + '<h2>请求与响应数据模型</h2><details><summary>展开模型定义</summary><pre>' + models + '</pre></details></main></body></html>'
