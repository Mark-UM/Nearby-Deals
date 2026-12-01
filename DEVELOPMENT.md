# 开发与验证记录

## 2026-12-01

- 已读取原仓库 main（99db8975b31df7d8eca732dd3ea9e809dc5d7bc4），原有基础 README。
- 采用 Vue 3 / Vite / Element Plus + FastAPI / SQLite。
- 前后端按 CONTRACT.md 协同实现。优惠券仅关联门店，无自身坐标。
- 核心领取规则在后端事务内执行；消费者使用明确标记的演示身份。
- 消费者端、管理端、后端、初始化与独立重置、跨平台启动脚本已完成。
- 23 项核心测试实际通过；包括并发、5 km 边界、重启持久化与管理修改生效。
- Linux 干净虚拟环境安装、npm ci、生产构建、标准 Python 入口启动与统一页面托管实际通过。
- Chromium 158 已完成消费者和管理端流程验证，复查 1440px/390px 布局；修复手机标题断行、后台固定列遮挡和日期弹层溢出。
- 实际页面截图位于 docs/screenshots；最终验证范围、未验证事项见 docs/ACCEPTANCE.md。
- 所有运行资源与 API 参考文档均由本地服务提供。GitHub 通过 Tree/Commit 批量写入，保留原始历史，不进行强推。
- Windows/macOS 实机启动、真实设备定位、其他浏览器仍需交付机人工确认。

后续接手请先查看 GitHub 当前提交、README 和 backend/tests，保留本地 backend/data 数据；不要重新生成项目或默认重置数据。
