import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import { restoreSession } from './auth/session'
import 'vuetify/styles'
import { createVuetify } from 'vuetify'
import {
  VApp,
  VAppBar,
  VAlert,
  VBtn,
  VCard,
  VCardText,
  VContainer,
  VList,
  VListItem,
  VListSubheader,
  VMain,
  VNavigationDrawer,
  VSelect,
  VCheckbox,
  VTextField,
} from 'vuetify/components'

const app = createApp(App)

app.use(createVuetify({
  components: {
    VApp,
    VAppBar,
    VAlert,
    VBtn,
    VCard,
    VCardText,
    VContainer,
    VList,
    VListItem,
    VListSubheader,
    VMain,
    VNavigationDrawer,
    VSelect,
    VCheckbox,
    VTextField,
  },
}))

async function startApp() {
  try {
    await restoreSession()
  } catch {
    // При недоступном сервере токен сохраняется для повторной попытки.
  }
  app.use(router)
  app.mount('#app')
}

startApp()
