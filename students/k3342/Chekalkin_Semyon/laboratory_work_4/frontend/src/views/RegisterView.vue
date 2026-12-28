<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { register, errorMessages } from '../auth/session'

const router = useRouter()
const username = ref('')
const password = ref('')
const confirmation = ref('')
const errors = ref([])
const loading = ref(false)

async function submit() {
  errors.value = []
  if (!username.value.trim() || !password.value || !confirmation.value) {
    errors.value = ['Заполните все поля.']
    return
  }
  if (password.value !== confirmation.value) {
    errors.value = ['Пароли не совпадают.']
    return
  }
  loading.value = true
  try {
    await register(username.value.trim(), password.value)
    await router.push({ name: 'login', query: { registered: '1' } })
  } catch (error) {
    errors.value = errorMessages(error)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Регистрация</h1>
  <v-card max-width="500">
    <v-card-text>
      <v-alert v-if="errors.length" type="error" class="mb-4">
        <div v-for="error in errors" :key="error">{{ error }}</div>
      </v-alert>
      <form @submit.prevent="submit">
        <v-text-field v-model="username" label="Имя пользователя" autocomplete="username" required />
        <v-text-field v-model="password" label="Пароль" type="password" autocomplete="new-password" required />
        <v-text-field v-model="confirmation" label="Подтвердите пароль" type="password" autocomplete="new-password" required />
        <v-btn type="submit" color="primary" :loading="loading">Зарегистрироваться</v-btn>
      </form>
      <p class="mt-4"><RouterLink to="/login">Уже есть учётная запись? Войти</RouterLink></p>
    </v-card-text>
  </v-card>
</template>
