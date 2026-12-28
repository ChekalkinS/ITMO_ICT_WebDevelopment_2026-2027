<script setup>
import { computed, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import { utcInput, toUtcIso, formatUtc } from '../utils/datetime'

const props = defineProps({
  flight: { type: Object, required: true },
  airports: { type: Array, required: true },
})
const emit = defineEmits(['updated'])
const form = ref(null)
const editingId = ref(null)
const saving = ref(false)
const errors = ref([])
const message = ref('')

const airportOptions = computed(() => props.airports.map(airport => ({
  title: `${airport.name} (${airport.city})`, value: airport.id,
})))

function airportName(id) {
  return airportOptions.value.find(airport => airport.value === id)?.title || `Аэропорт ${id}`
}

function create() {
  editingId.value = null
  form.value = { airport: null, sequence_number: 1, arrival_at: '', departure_at: '' }
  errors.value = []
  message.value = ''
}

function edit(stop) {
  editingId.value = stop.id
  form.value = {
    airport: stop.airport, sequence_number: stop.sequence_number,
    arrival_at: utcInput(stop.arrival_at), departure_at: utcInput(stop.departure_at),
  }
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  const sequence = Number(form.value.sequence_number)
  if (!form.value.airport || !Number.isInteger(sequence) || sequence < 1 ||
      !form.value.arrival_at || !form.value.departure_at) {
    errors.value = ['Выберите аэропорт, укажите положительный целый порядковый номер и время.']
    return
  }
  const arrival = new Date(`${form.value.arrival_at}Z`)
  const departure = new Date(`${form.value.departure_at}Z`)
  if (!(new Date(props.flight.departure_at) < arrival && arrival < departure && departure < new Date(props.flight.arrival_at))) {
    errors.value = ['Время прибытия и вылета посадки должно следовать по порядку внутри интервала рейса.']
    return
  }
  saving.value = true
  try {
    const body = {
      ...form.value, flight: props.flight.id, sequence_number: sequence,
      arrival_at: toUtcIso(form.value.arrival_at), departure_at: toUtcIso(form.value.departure_at),
    }
    const path = editingId.value ? `transit-stops/${editingId.value}/` : 'transit-stops/'
    await apiRequest(path, { method: editingId.value ? 'PATCH' : 'POST', body })
    form.value = null
    emit('updated', props.flight.id)
    message.value = 'Транзитная посадка сохранена.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove(stop) {
  if (!window.confirm('Удалить транзитную посадку?')) return
  errors.value = []
  message.value = ''
  try {
    await apiRequest(`transit-stops/${stop.id}/`, { method: 'DELETE' })
    if (editingId.value === stop.id) form.value = null
    emit('updated', props.flight.id)
    message.value = 'Транзитная посадка удалена.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h3 class="text-h6 mt-6 mb-4">Транзитные посадки</h3>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <p v-if="!flight.transit_stops.length">Транзитных посадок нет.</p>
  <ul v-else class="ml-6 mb-4">
    <li v-for="stop in flight.transit_stops" :key="stop.id" class="mb-4">
      <p>{{ stop.sequence_number }}. {{ airportName(stop.airport) }}</p>
      <p>Прибытие: {{ formatUtc(stop.arrival_at) }}</p>
      <p>Вылет: {{ formatUtc(stop.departure_at) }}</p>
      <v-btn class="mr-2 mt-2" size="small" @click="edit(stop)">Изменить</v-btn>
      <v-btn color="error" class="mt-2" size="small" @click="remove(stop)">Удалить</v-btn>
    </li>
  </ul>
  <v-btn color="primary" class="mt-2 mb-4" @click="create">Добавить посадку</v-btn>
  <form v-if="form" @submit.prevent="save">
    <h4 class="text-subtitle-1 mb-4">{{ editingId ? 'Изменить посадку' : 'Новая посадка' }}</h4>
    <v-select v-model="form.airport" :items="airportOptions" label="Аэропорт" />
    <v-text-field v-model="form.sequence_number" label="Порядковый номер" type="number" min="1" step="1" required />
    <v-text-field v-model="form.arrival_at" label="Время прибытия (UTC)" type="datetime-local" step="0.001" required />
    <v-text-field v-model="form.departure_at" label="Время вылета (UTC)" type="datetime-local" step="0.001" required />
    <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
    <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
  </form>
</template>
