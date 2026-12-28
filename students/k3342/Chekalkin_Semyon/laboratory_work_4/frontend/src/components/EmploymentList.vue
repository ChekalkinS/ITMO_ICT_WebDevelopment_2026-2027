<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'

const props = defineProps({ employeeId: { type: Number, required: true } })
const employments = ref([])
const airlines = ref([])
const form = ref(null)
const editingId = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')

function airlineName(id) {
  return airlines.value.find(airline => airline.id === id)?.name || `Авиакомпания ${id}`
}

async function load() {
  const records = await apiRequest('employments/')
  employments.value = records.filter(record => record.employee === props.employeeId)
}

onMounted(async () => {
  try {
    airlines.value = await apiRequest('airlines/')
    await load()
  } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  editingId.value = null
  form.value = { airline: null, hired_on: '', ended_on: '' }
  errors.value = []
  message.value = ''
}

function edit(item) {
  editingId.value = item.id
  form.value = { airline: item.airline, hired_on: item.hired_on, ended_on: item.ended_on || '' }
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  if (!form.value.airline || !form.value.hired_on) {
    errors.value = ['Выберите авиакомпанию и дату приёма.']
    return
  }
  if (form.value.ended_on && form.value.ended_on < form.value.hired_on) {
    errors.value = ['Дата окончания не может быть раньше даты приёма.']
    return
  }
  saving.value = true
  try {
    const body = { ...form.value, employee: props.employeeId, ended_on: form.value.ended_on || null }
    const path = editingId.value ? `employments/${editingId.value}/` : 'employments/'
    await apiRequest(path, { method: editingId.value ? 'PATCH' : 'POST', body })
    form.value = null
    await load()
    message.value = 'Запись о трудоустройстве сохранена.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove(item) {
  if (!window.confirm('Удалить запись о трудоустройстве?')) return
  errors.value = []
  message.value = ''
  try {
    await apiRequest(`employments/${item.id}/`, { method: 'DELETE' })
    if (editingId.value === item.id) form.value = null
    await load()
    message.value = 'Запись удалена.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h3 class="text-h6 mt-6 mb-4">История трудоустройства</h3>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <p v-if="loading">Загрузка...</p>
  <p v-else-if="!employments.length && !errors.length">Записей о трудоустройстве нет.</p>
  <ul v-else class="ml-6 mb-4">
    <li v-for="item in employments" :key="item.id" class="mb-4">
      <p>{{ airlineName(item.airline) }}: {{ item.hired_on }} — {{ item.ended_on || 'по настоящее время' }}</p>
      <v-btn class="mr-2 mt-2" size="small" @click="edit(item)">Изменить</v-btn>
      <v-btn color="error" size="small" class="mt-2" @click="remove(item)">Удалить</v-btn>
    </li>
  </ul>
  <v-btn color="primary" class="mt-2 mb-4" @click="create">Добавить трудоустройство</v-btn>
  <form v-if="form" @submit.prevent="save">
    <h4 class="text-subtitle-1 mb-4">{{ editingId ? 'Изменить трудоустройство' : 'Новое трудоустройство' }}</h4>
    <v-select v-model="form.airline" :items="airlines" item-title="name" item-value="id" label="Авиакомпания" />
    <v-text-field v-model="form.hired_on" label="Дата приёма" type="date" required />
    <v-text-field v-model="form.ended_on" label="Дата окончания (если есть)" type="date" />
    <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
    <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
  </form>
</template>
