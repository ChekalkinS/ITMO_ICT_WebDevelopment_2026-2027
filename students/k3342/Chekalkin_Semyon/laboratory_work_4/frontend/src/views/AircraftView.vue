<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'

const aircraft = ref([])
const airlines = ref([])
const models = ref([])
const selected = ref(null)
const form = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')
const airlineOptions = computed(() => airlines.value.map(a => ({ title: a.name, value: a.id })))
const modelOptions = computed(() => models.value.map(m => ({ title: `${m.manufacturer} ${m.model_name}`, value: m.id })))

function name(options, id) {
  return options.find(item => item.value === id)?.title || `Запись ${id}`
}

async function load() {
  ;[aircraft.value, airlines.value, models.value] = await Promise.all([
    apiRequest('aircraft/'), apiRequest('airlines/'), apiRequest('aircraft-models/'),
  ])
}

onMounted(async () => {
  try { await load() } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  selected.value = null
  form.value = { registration_number: '', airline: null, aircraft_model: null, seat_capacity: null, cruise_speed_kmh: null, is_under_repair: false }
  errors.value = []
  message.value = ''
}

function select(item) {
  selected.value = item
  form.value = null
  errors.value = []
  message.value = ''
}

function edit() {
  const { registration_number, airline, aircraft_model, seat_capacity, cruise_speed_kmh, is_under_repair } = selected.value
  form.value = { registration_number, airline, aircraft_model, seat_capacity, cruise_speed_kmh, is_under_repair }
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  if (!form.value.registration_number.trim() || !form.value.airline || !form.value.aircraft_model ||
      !Number.isInteger(Number(form.value.seat_capacity)) || Number(form.value.seat_capacity) <= 0 ||
      !Number.isInteger(Number(form.value.cruise_speed_kmh)) || Number(form.value.cruise_speed_kmh) <= 0) {
    errors.value = ['Заполните все поля. Вместимость и скорость должны быть положительными целыми числами.']
    return
  }
  saving.value = true
  try {
    const body = { ...form.value, registration_number: form.value.registration_number.trim(),
      seat_capacity: Number(form.value.seat_capacity), cruise_speed_kmh: Number(form.value.cruise_speed_kmh) }
    const path = selected.value ? `aircraft/${selected.value.id}/` : 'aircraft/'
    const item = await apiRequest(path, { method: selected.value ? 'PATCH' : 'POST', body })
    await load()
    select(item)
    message.value = 'Данные самолёта сохранены.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove() {
  if (!window.confirm('Удалить самолёт?')) return
  errors.value = []
  try {
    await apiRequest(`aircraft/${selected.value.id}/`, { method: 'DELETE' })
    selected.value = null
    await load()
    message.value = 'Самолёт удалён.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Самолёты</h1>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <v-btn color="primary" class="mb-4" @click="create">Добавить самолёт</v-btn>
  <div class="record-layout">
    <div class="record-list">
      <p v-if="loading">Загрузка...</p>
      <p v-else-if="!aircraft.length && !errors.length">Самолётов пока нет.</p>
      <ul v-else class="mb-6 ml-6">
        <li v-for="item in aircraft" :key="item.id" class="mb-2">
          <a href="#" @click.prevent="select(item)">{{ item.registration_number }} — {{ name(modelOptions, item.aircraft_model) }}</a>
          — {{ name(airlineOptions, item.airline) }}, мест: {{ item.seat_capacity }}, скорость: {{ item.cruise_speed_kmh }} км/ч,
          {{ item.is_under_repair ? 'в ремонте' : 'не в ремонте' }}
        </li>
      </ul>
    </div>
    <div class="record-detail">

      <v-card v-if="form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ selected ? 'Изменить самолёт' : 'Новый самолёт' }}</h2>
          <p v-if="!airlines.length || !models.length" class="mb-4">Сначала добавьте авиакомпанию и модель самолёта.</p>
          <form @submit.prevent="save">
            <v-text-field v-model="form.registration_number" label="Бортовой номер" maxlength="20" required />
            <v-select v-model="form.airline" :items="airlineOptions" label="Авиакомпания" />
            <v-select v-model="form.aircraft_model" :items="modelOptions" label="Модель самолёта" />
            <v-text-field v-model="form.seat_capacity" label="Вместимость" type="number" min="1" step="1" required />
            <v-text-field v-model="form.cruise_speed_kmh" label="Крейсерская скорость, км/ч" type="number" min="1" step="1" required />
            <v-checkbox v-model="form.is_under_repair" label="Находится в ремонте" />
            <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
            <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
          </form>
        </v-card-text>
      </v-card>

      <v-card v-if="selected && !form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">Карточка самолёта</h2>
          <p><strong>Бортовой номер:</strong> {{ selected.registration_number }}</p>
          <p><strong>Авиакомпания:</strong> {{ name(airlineOptions, selected.airline) }}</p>
          <p><strong>Модель:</strong> {{ name(modelOptions, selected.aircraft_model) }}</p>
          <p><strong>Вместимость:</strong> {{ selected.seat_capacity }}</p>
          <p><strong>Крейсерская скорость:</strong> {{ selected.cruise_speed_kmh }} км/ч</p>
          <p><strong>В ремонте:</strong> {{ selected.is_under_repair ? 'Да' : 'Нет' }}</p>
          <v-btn class="mt-4 mr-2" @click="edit">Изменить</v-btn>
          <v-btn class="mt-4" color="error" @click="remove">Удалить</v-btn>
        </v-card-text>
      </v-card>
    </div>
  </div>
</template>
