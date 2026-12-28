<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import CrewMembers from '../components/CrewMembers.vue'

const crews = ref([])
const selected = ref(null)
const form = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')

async function load() {
  crews.value = await apiRequest('crews/')
}

onMounted(async () => {
  try { await load() } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  selected.value = null
  form.value = { name: '' }
  errors.value = []
  message.value = ''
}

function select(crew) {
  selected.value = crew
  form.value = null
  errors.value = []
  message.value = ''
}

function edit() {
  form.value = { name: selected.value.name }
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  if (!form.value.name.trim()) {
    errors.value = ['Введите название экипажа.']
    return
  }
  saving.value = true
  try {
    const path = selected.value ? `crews/${selected.value.id}/` : 'crews/'
    const item = await apiRequest(path, {
      method: selected.value ? 'PATCH' : 'POST', body: { name: form.value.name.trim() },
    })
    await load()
    select(item)
    message.value = 'Экипаж сохранён.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove() {
  if (!window.confirm('Удалить экипаж?')) return
  errors.value = []
  message.value = ''
  try {
    await apiRequest(`crews/${selected.value.id}/`, { method: 'DELETE' })
    selected.value = null
    await load()
    message.value = 'Экипаж удалён.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Экипажи</h1>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <v-btn class="mb-4" color="primary" @click="create">Добавить экипаж</v-btn>
  <div class="record-layout">
    <div class="record-list">
      <p v-if="loading">Загрузка...</p>
      <p v-else-if="!crews.length && !errors.length">Экипажей пока нет.</p>
      <ul v-else class="mb-6 ml-6">
        <li v-for="crew in crews" :key="crew.id" class="mb-2">
          <a href="#" @click.prevent="select(crew)">{{ crew.name }}</a>
        </li>
      </ul>
    </div>
    <div class="record-detail">

      <v-card v-if="form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ selected ? 'Изменить экипаж' : 'Новый экипаж' }}</h2>
          <form @submit.prevent="save">
            <v-text-field v-model="form.name" label="Название экипажа" maxlength="100" required />
            <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
            <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
          </form>
        </v-card-text>
      </v-card>

      <v-card v-if="selected && !form" max-width="700">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ selected.name }}</h2>
          <v-btn class="mr-2" @click="edit">Изменить</v-btn>
          <v-btn color="error" @click="remove">Удалить</v-btn>
          <CrewMembers :key="selected.id" :crew-id="selected.id" />
        </v-card-text>
      </v-card>
    </div>
  </div>
</template>
