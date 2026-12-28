<script setup>
import { ref } from 'vue'
import { apiRequest } from '../api/client'
import { session, errorMessages } from '../auth/session'

const newUsername = ref('')
const usernamePassword = ref('')
const currentPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const usernameErrors = ref([])
const passwordErrors = ref([])
const usernameMessage = ref('')
const passwordMessage = ref('')
const changingUsername = ref(false)
const changingPassword = ref(false)

async function changeUsername() {
  usernameErrors.value = []
  usernameMessage.value = ''
  if (!newUsername.value.trim() || !usernamePassword.value) {
    usernameErrors.value = ['Заполните все поля.']
    return
  }
  changingUsername.value = true
  try {
    const name = newUsername.value.trim()
    await apiRequest('auth/users/set_username/', {
      method: 'POST',
      body: { new_username: name, current_password: usernamePassword.value },
    })
    session.user.username = name
    newUsername.value = ''
    usernamePassword.value = ''
    usernameMessage.value = 'Имя пользователя изменено.'
  } catch (error) {
    usernameErrors.value = errorMessages(error)
  } finally {
    changingUsername.value = false
  }
}

async function changePassword() {
  passwordErrors.value = []
  passwordMessage.value = ''
  if (!currentPassword.value || !newPassword.value || !confirmPassword.value) {
    passwordErrors.value = ['Заполните все поля.']
    return
  }
  if (newPassword.value !== confirmPassword.value) {
    passwordErrors.value = ['Новые пароли не совпадают.']
    return
  }
  changingPassword.value = true
  try {
    await apiRequest('auth/users/set_password/', {
      method: 'POST',
      body: { current_password: currentPassword.value, new_password: newPassword.value },
    })
    currentPassword.value = ''
    newPassword.value = ''
    confirmPassword.value = ''
    passwordMessage.value = 'Пароль изменён.'
  } catch (error) {
    passwordErrors.value = errorMessages(error)
  } finally {
    changingPassword.value = false
  }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Учётная запись</h1>
  <p class="mb-4">Имя пользователя: <strong>{{ session.user.username }}</strong></p>

  <v-card max-width="500" class="mb-6">
    <v-card-text>
      <h2 class="text-h6 mb-4">Изменить имя пользователя</h2>
      <v-alert v-if="usernameMessage" type="success" class="mb-4">{{ usernameMessage }}</v-alert>
      <v-alert v-if="usernameErrors.length" type="error" class="mb-4">
        <div v-for="error in usernameErrors" :key="error">{{ error }}</div>
      </v-alert>
      <form @submit.prevent="changeUsername">
        <v-text-field v-model="newUsername" label="Новое имя пользователя" required />
        <v-text-field v-model="usernamePassword" label="Текущий пароль" type="password" autocomplete="current-password" required />
        <v-btn type="submit" color="primary" :loading="changingUsername">Сохранить имя</v-btn>
      </form>
    </v-card-text>
  </v-card>

  <v-card max-width="500">
    <v-card-text>
      <h2 class="text-h6 mb-4">Изменить пароль</h2>
      <v-alert v-if="passwordMessage" type="success" class="mb-4">{{ passwordMessage }}</v-alert>
      <v-alert v-if="passwordErrors.length" type="error" class="mb-4">
        <div v-for="error in passwordErrors" :key="error">{{ error }}</div>
      </v-alert>
      <form @submit.prevent="changePassword">
        <v-text-field v-model="currentPassword" label="Текущий пароль" type="password" autocomplete="current-password" required />
        <v-text-field v-model="newPassword" label="Новый пароль" type="password" autocomplete="new-password" required />
        <v-text-field v-model="confirmPassword" label="Подтвердите новый пароль" type="password" autocomplete="new-password" required />
        <v-btn type="submit" color="primary" :loading="changingPassword">Сохранить пароль</v-btn>
      </form>
    </v-card-text>
  </v-card>
</template>
