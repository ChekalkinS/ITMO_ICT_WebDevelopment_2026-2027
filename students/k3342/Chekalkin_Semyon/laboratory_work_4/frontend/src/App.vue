<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { session, logout } from './auth/session'

const router = useRouter()
const logoutError = ref('')
const loggingOut = ref(false)

async function handleLogout() {
  loggingOut.value = true
  logoutError.value = ''
  try {
    await logout()
    await router.push('/login')
  } catch (error) {
    logoutError.value = error.message
  } finally {
    loggingOut.value = false
  }
}
</script>

<template>
  <v-app>
    <v-app-bar title="Аэропорт" color="primary" />
    <v-navigation-drawer permanent>
      <v-list>
        <v-list-subheader>Разделы приложения</v-list-subheader>
        <v-list-item title="Главная" to="/" exact />
        <template v-if="!session.user">
          <v-list-item title="Вход" to="/login" />
          <v-list-item title="Регистрация" to="/register" />
        </template>
        <template v-else>
          <v-list-item :title="session.user.username" to="/account" />
          <v-list-item title="Выход" :disabled="loggingOut" @click="handleLogout" />
        </template>
        <template v-if="session.user && session.user.is_staff">
          <v-list-item title="Аэропорты" to="/airports" />
          <v-list-item title="Модели самолётов" to="/aircraft-models" />
          <v-list-item title="Авиакомпании" to="/airlines" />
          <v-list-item title="Маршруты" to="/routes" />
          <v-list-item title="Самолёты" to="/aircraft" />
          <v-list-item title="Работники" to="/employees" />
          <v-list-item title="Экипажи" to="/crews" />
          <v-list-item title="Рейсы" to="/flights" />
          <v-list-item title="Аналитика" to="/analytics" />
        </template>
      </v-list>
    </v-navigation-drawer>
    <v-main>
      <v-container class="pa-6">
        <v-alert v-if="logoutError" type="error" class="mb-4">{{ logoutError }}</v-alert>
        <RouterView :key="$route.path" />
      </v-container>
    </v-main>
  </v-app>
</template>

<style>
.record-layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.4fr);
  gap: 24px;
  align-items: start;
}
.record-list {
  max-height: 65vh;
  overflow-y: auto;
  overflow-wrap: anywhere;
}
.record-detail {
  overflow-wrap: anywhere;
}
@media (max-width: 1050px) {
  .record-layout {
    grid-template-columns: 1fr;
  }
}
</style>
