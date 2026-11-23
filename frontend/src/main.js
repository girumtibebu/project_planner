import './index.css'

import { createApp } from 'vue'
import { FrappeUI, setConfig, frappeRequest, useTheme } from 'frappe-ui'
import App from './App.vue'
import router from './router'
import { startLive } from './live'

setConfig('resourceFetcher', frappeRequest)
// apply the saved (or the system's) light or dark theme before the first screen
useTheme()

// benches other than the first use another socket port (e.g. 9001), so take it from the server
const app = createApp(App)
  .use(FrappeUI, { socketio: { port: Number(window.socketio_port) || 9000 } })
  .use(router)
startLive()
app.mount('#app')
