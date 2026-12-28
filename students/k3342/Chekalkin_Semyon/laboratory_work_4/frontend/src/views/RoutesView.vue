<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'

const routes = ref([])
const airports = ref([])
const selected = ref(null)
const form = ref(null)
const leaders = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')
const airportOptions = computed(() => airports.value.map(a => ({
  title: `${a.name} (${a.city}, ${a.country})`, value: a.id,
})))

function airportName(id) {
  return airportOptions.value.find(airport => airport.value === id)?.title || `Аэропорт ${id}`
}

async function load() {
  ;[routes.value, airports.value] = await Promise.all([
    apiRequest('routes/'), apiRequest('airports/'),
  ])
}

onMounted(async () => {
  try { await load() } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  selected.value = null
  form.value = { origin_airport: null, destination_airport: null }
  errors.value = []
  message.value = ''
}

function edit() {
  form.value = {
    origin_airport: selected.value.origin_airport,
    destination_airport: selected.value.destination_airport,
  }
  errors.value = []
  message.value = ''
}

async function select(route) {
  selected.value = route
  form.value = null
  leaders.value = null
  errors.value = []
  message.value = ''
  try { leaders.value = await apiRequest(`routes/${route.id}/top-models/`) }
  catch (error) { errors.value = errorMessages(error) }
}

async function save() {
  errors.value = []
  if (!form.value.origin_airport || !form.value.destination_airport) {
    errors.value = ['Выберите аэропорты отправления и назначения.']
    return
  }
  if (form.value.origin_airport === form.value.destination_airport) {
    errors.value = ['Аэропорты отправления и назначения должны различаться.']
    return
  }
  saving.value = true
  try {
    const path = selected.value ? `routes/${selected.value.id}/` : 'routes/'
    const item = await apiRequest(path, { method: selected.value ? 'PATCH' : 'POST', body: form.value })
    await load()
    await select(item)
    message.value = 'Маршрут сохранён.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove() {
  if (!window.confirm('Удалить маршрут?')) return
  errors.value = []
  try {
    await apiRequest(`routes/${selected.value.id}/`, { method: 'DELETE' })
    selected.value = null
    await load()
    message.value = 'Маршрут удалён.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Маршруты</h1>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <v-btn color="primary" class="mb-4" @click="create">Добавить маршрут</v-btn>
  <div class="record-layout">
    <div class="record-list">
      <p v-if="loading">Загрузка...</p>
      <p v-else-if="!routes.length && !errors.length">Маршрутов пока нет.</p>
      <ul v-else class="mb-6 ml-6">
        <li v-for="route in routes" :key="route.id" class="mb-2">
          <a href="#" @click.prevent="select(route)">{{ airportName(route.origin_airport) }} → {{ airportName(route.destination_airport) }}</a>
        </li>
      </ul>
    </div>
    <div class="record-detail">

      <v-card v-if="form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ selected ? 'Изменить маршрут' : 'Новый маршрут' }}</h2>
          <p v-if="airports.length < 2" class="mb-4">Для создания маршрута нужны как минимум два аэропорта.</p>
          <form @submit.prevent="save">
            <v-select v-model="form.origin_airport" :items="airportOptions" label="Аэропорт отправления" />
            <v-select v-model="form.destination_airport" :items="airportOptions" label="Аэропорт назначения" />
            <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
            <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
          </form>
        </v-card-text>
      </v-card>

      <v-card v-if="selected && !form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">Карточка маршрута</h2>
          <p><strong>Отправление:</strong> {{ airportName(selected.origin_airport) }}</p>
          <p><strong>Назначение:</strong> {{ airportName(selected.destination_airport) }}</p>
          <v-btn class="mt-4 mr-2" @click="edit">Изменить</v-btn>
          <v-btn class="mt-4" color="error" @click="remove">Удалить</v-btn>
          <h3 class="text-h6 mt-4">Востребованные модели</h3>
          <p v-if="leaders === null && !errors.length">Загрузка...</p>
          <p v-else-if="leaders && !leaders.length">На маршруте пока нет рейсов.</p>
          <ul v-else-if="leaders" class="ml-6">
            <li v-for="model in leaders" :key="model.id">
              {{ model.manufacturer }} {{ model.model_name }} — рейсов: {{ model.flight_count }}
            </li>
          </ul>
        </v-card-text>
      </v-card>
    </div>
  </div>
</template>
