<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { login, errorMessages } from '../auth/session'

const router = useRouter()
const route = useRoute()
const username = ref('')
const password = ref('')
const errors = ref([])
const loading = ref(false)

async function submit() {
  errors.value = []
  if (!username.value.trim() || !password.value) {
    errors.value = ['Введите имя пользователя и пароль.']
    return
  }
  loading.value = true
  try {
    await login(username.value.trim(), password.value)
    await router.push('/')
  } catch (error) {
    errors.value = errorMessages(error)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Вход</h1>
  <v-card max-width="500">
    <v-card-text>
      <v-alert v-if="route.query.registered" type="success" class="mb-4">
        Учётная запись создана. Войдите в систему. Для доступа к данным аэропорта нужны права администратора.
      </v-alert>
      <v-alert v-if="errors.length" type="error" class="mb-4">
        <div v-for="error in errors" :key="error">{{ error }}</div>
      </v-alert>
      <form @submit.prevent="submit">
        <v-text-field v-model="username" label="Имя пользователя" autocomplete="username" required />
        <v-text-field v-model="password" label="Пароль" type="password" autocomplete="current-password" required />
        <v-btn type="submit" color="primary" :loading="loading">Войти</v-btn>
      </form>
      <p class="mt-4"><RouterLink to="/register">Зарегистрироваться</RouterLink></p>
    </v-card-text>
  </v-card>
</template>
