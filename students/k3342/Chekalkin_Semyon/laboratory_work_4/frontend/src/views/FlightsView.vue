<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import { utcInput, toUtcIso, formatUtc } from '../utils/datetime'
import TransitStops from '../components/TransitStops.vue'
import FlightAssignments from '../components/FlightAssignments.vue'

const flights = ref([])
const routes = ref([])
const airports = ref([])
const aircraft = ref([])
const crews = ref([])
const selected = ref(null)
const freeSeats = ref(null)
const form = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')

function airportName(id) {
  const airport = airports.value.find(item => item.id === id)
  return airport ? `${airport.name} (${airport.city})` : `Аэропорт ${id}`
}

const routeOptions = computed(() => routes.value.map(route => ({
  title: `${airportName(route.origin_airport)} → ${airportName(route.destination_airport)}`,
  value: route.id,
})))
const aircraftOptions = computed(() => aircraft.value.map(item => ({
  title: `${item.registration_number} (${item.seat_capacity} мест${item.is_under_repair ? ', в ремонте' : ''})`, value: item.id,
})))
const crewOptions = computed(() => crews.value.map(crew => ({ title: crew.name, value: crew.id })))

function name(options, id) {
  return options.find(item => item.value === id)?.title || `Запись ${id}`
}

async function load() {
  const data = await Promise.all([
    apiRequest('flights/'), apiRequest('routes/'), apiRequest('airports/'),
    apiRequest('aircraft/'), apiRequest('crews/'),
  ])
  ;[flights.value, routes.value, airports.value, aircraft.value, crews.value] = data
}

onMounted(async () => {
  try { await load() } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  selected.value = null
  freeSeats.value = null
  form.value = {
    flight_number: '', route: null, aircraft: null, crew: null,
    distance_km: '', departure_at: '', arrival_at: '', tickets_sold: 0,
  }
  errors.value = []
  message.value = ''
}

async function select(flight) {
  selected.value = flight
  form.value = null
  freeSeats.value = null
  errors.value = []
  message.value = ''
  try {
    const [detail, seats] = await Promise.all([
      apiRequest(`flights/${flight.id}/`), apiRequest(`flights/${flight.id}/free-seats/`),
    ])
    if (selected.value?.id === flight.id) {
      selected.value = detail
      freeSeats.value = seats
    }
  } catch (error) { errors.value = errorMessages(error) }
}

async function refreshFlight(id) {
  if (selected.value?.id !== id) return
  try {
    const detail = await apiRequest(`flights/${id}/`)
    if (selected.value?.id === id) selected.value = detail
  } catch (error) { errors.value = errorMessages(error) }
}

function edit() {
  const flight = selected.value
  form.value = {
    flight_number: flight.flight_number, route: flight.route, aircraft: flight.aircraft,
    crew: flight.crew, distance_km: flight.distance_km,
    departure_at: utcInput(flight.departure_at), arrival_at: utcInput(flight.arrival_at),
    tickets_sold: flight.tickets_sold,
  }
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  const flight = form.value
  const tickets = Number(flight.tickets_sold)
  if (!flight.flight_number.trim() || !flight.route || !flight.aircraft || !flight.crew ||
      !flight.departure_at || !flight.arrival_at || !(Number(flight.distance_km) > 0) ||
      flight.tickets_sold === '' || flight.tickets_sold === null || !Number.isInteger(tickets) || tickets < 0) {
    errors.value = ['Заполните все поля. Расстояние должно быть положительным, число билетов — неотрицательным целым числом.']
    return
  }
  if (new Date(`${flight.arrival_at}Z`) <= new Date(`${flight.departure_at}Z`)) {
    errors.value = ['Время прибытия должно быть позже времени вылета.']
    return
  }
  saving.value = true
  try {
    const body = {
      ...flight, flight_number: flight.flight_number.trim(), tickets_sold: tickets,
      departure_at: toUtcIso(flight.departure_at), arrival_at: toUtcIso(flight.arrival_at),
    }
    const path = selected.value ? `flights/${selected.value.id}/` : 'flights/'
    const result = await apiRequest(path, { method: selected.value ? 'PATCH' : 'POST', body })
    await load()
    await select(result)
    message.value = 'Рейс сохранён.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove() {
  if (!window.confirm('Удалить рейс?')) return
  errors.value = []
  message.value = ''
  try {
    await apiRequest(`flights/${selected.value.id}/`, { method: 'DELETE' })
    selected.value = null
    freeSeats.value = null
    await load()
    message.value = 'Рейс удалён.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Рейсы</h1>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <v-btn class="mb-4" color="primary" @click="create">Добавить рейс</v-btn>
  <div class="record-layout">
    <div class="record-list">
      <p v-if="loading">Загрузка...</p>
      <p v-else-if="!flights.length && !errors.length">Рейсов пока нет.</p>
      <ul v-else class="mb-6 ml-6">
        <li v-for="flight in flights" :key="flight.id" class="mb-4">
          <a href="#" @click.prevent="select(flight)">{{ flight.flight_number }} — {{ name(routeOptions, flight.route) }}</a>
          <p>{{ formatUtc(flight.departure_at) }} — {{ formatUtc(flight.arrival_at) }}</p>
          <p>Борт: {{ name(aircraftOptions, flight.aircraft) }}; экипаж: {{ name(crewOptions, flight.crew) }}; продано билетов: {{ flight.tickets_sold }}</p>
        </li>
      </ul>
    </div>
    <div class="record-detail">

      <v-card v-if="form" max-width="700">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ selected ? 'Изменить рейс' : 'Новый рейс' }}</h2>
          <p v-if="!routes.length || !aircraft.length || !crews.length" class="mb-4">
            Для создания рейса необходимы маршрут, самолёт и экипаж.
          </p>
          <form @submit.prevent="save">
            <v-text-field v-model="form.flight_number" label="Номер рейса" maxlength="16" required />
            <v-select v-model="form.route" :items="routeOptions" label="Маршрут" />
            <v-select v-model="form.aircraft" :items="aircraftOptions" label="Самолёт" />
            <v-select v-model="form.crew" :items="crewOptions" label="Экипаж" />
            <p v-if="selected && selected.crew !== form.crew" class="mb-4">При смене экипажа назначения на рейс будут сформированы заново, допуски сбросятся.</p>
            <v-text-field v-model="form.distance_km" label="Расстояние, км" type="number" min="0.01" step="0.01" required />
            <v-text-field v-model="form.departure_at" label="Время вылета (UTC)" type="datetime-local" step="0.001" required />
            <v-text-field v-model="form.arrival_at" label="Время прибытия (UTC)" type="datetime-local" step="0.001" required />
            <v-text-field v-model="form.tickets_sold" label="Продано билетов" type="number" min="0" step="1" required />
            <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
            <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
          </form>
        </v-card-text>
      </v-card>

      <v-card v-if="selected && !form" max-width="700">
        <v-card-text>
          <h2 class="text-h6 mb-4">Рейс {{ selected.flight_number }}</h2>
          <p><strong>Маршрут:</strong> {{ name(routeOptions, selected.route) }}</p>
          <p><strong>Самолёт:</strong> {{ name(aircraftOptions, selected.aircraft) }}</p>
          <p><strong>Экипаж:</strong> {{ name(crewOptions, selected.crew) }}</p>
          <p><strong>Расстояние:</strong> {{ selected.distance_km }} км</p>
          <p><strong>Вылет:</strong> {{ formatUtc(selected.departure_at) }}</p>
          <p><strong>Прибытие:</strong> {{ formatUtc(selected.arrival_at) }}</p>
          <p><strong>Продано билетов:</strong> {{ selected.tickets_sold }}</p>
          <template v-if="freeSeats">
            <p><strong>Вместимость:</strong> {{ freeSeats.seat_capacity }}</p>
            <p><strong>Свободных мест:</strong> {{ freeSeats.free_seats }}</p>
            <p>{{ freeSeats.has_free_seats ? 'Свободные места есть.' : 'Свободных мест нет.' }}</p>
          </template>
          <p v-else-if="!errors.length">Загрузка сведений о свободных местах...</p>
          <p v-if="selected.crew_ready !== undefined"><strong>Готовность экипажа:</strong> {{ selected.crew_ready ? 'Готов' : 'Не готов' }}</p>
          <v-btn class="mt-4 mr-2" @click="edit">Изменить</v-btn>
          <v-btn class="mt-4" color="error" @click="remove">Удалить</v-btn>
          <TransitStops v-if="selected.transit_stops" :key="'stops-' + selected.id" :flight="selected" :airports="airports" @updated="refreshFlight" />
          <FlightAssignments :key="'assignments-' + selected.id" :flight-id="selected.id" @updated="refreshFlight" />
        </v-card-text>
      </v-card>
    </div>
  </div>
</template>
