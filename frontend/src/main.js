import { createApp } from 'vue'
import './styles/base.css'
import App from './App.vue'
import router, { setAppInstance } from './router'

const app = createApp(App)
setAppInstance(app)
app.use(router).mount('#app')
