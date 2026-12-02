import ElementPlus from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import 'element-plus/dist/index.css'
import './styles/admin-theme.css'

let installed = false

export function installAdminUI(app) {
  if (installed) return
  installed = true
  app.use(ElementPlus, { locale: zhCn })
}
