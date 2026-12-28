<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import { formatUtc } from '../utils/datetime'

const airports = ref([])
const routes = ref([])
const flights = ref([])
const airlines = ref([])
const loading = ref(true)
const errors = ref([])

const routeId = ref(null)
const threshold = ref(50)
const flightId = ref(null)
const airlineId = ref(null)
const date = ref('')

function reportState() {
  return reactive({ data: null, errors: [], loading: false, label: '' })
}

const topModels = reportState()
const underOccupied = reportState()
const freeSeats = reportState()
const repairCount = reportState()
const employeeCount = reportState()
const ownerFleet = reportState()

function airportName(id) {
  const airport = airports.value.find(item => item.id === id)
  return airport ? `${airport.name} (${airport.city})` : `Аэропорт ${id}`
}

function routeName(route) {
  return `${airportName(route.origin_airport)} → ${airportName(route.destination_airport)}`
}

function flightName(flight) {
  const route = routes.value.find(item => item.id === flight.route)
  return `${flight.flight_number} — ${route ? routeName(route) : `Маршрут ${flight.route}`}, ${formatUtc(flight.departure_at)}`
}

const routeOptions = computed(() => routes.value.map(route => ({ title: routeName(route), value: route.id })))
const flightOptions = computed(() => flights.value.map(flight => ({ title: flightName(flight), value: flight.id })))

onMounted(async () => {
  try {
    const data = await Promise.all([
      apiRequest('airports/'), apiRequest('routes/'), apiRequest('flights/'), apiRequest('airlines/'),
    ])
    ;[airports.value, routes.value, flights.value, airlines.value] = data
  } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

async function runReport(report, path, params, label = '') {
  report.data = null
  report.errors = []
  report.label = label
  report.loading = true
  try { report.data = await apiRequest(path, { params }) }
  catch (error) { report.errors = errorMessages(error) }
  finally { report.loading = false }
}

function loadTopModels() {
  if (!routeId.value) return
  const route = routes.value.find(item => item.id === routeId.value)
  return runReport(topModels, `routes/${routeId.value}/top-models/`, undefined, routeName(route))
}

function loadUnderOccupied() {
  return runReport(underOccupied, 'routes/under-occupied/', { threshold: threshold.value }, `${threshold.value}%`)
}

function loadFreeSeats() {
  if (!flightId.value) return
  const flight = flights.value.find(item => item.id === flightId.value)
  return runReport(freeSeats, `flights/${flightId.value}/free-seats/`, undefined, flightName(flight))
}

function loadEmployeeCount() {
  if (!airlineId.value || !date.value) return
  const airline = airlines.value.find(item => item.id === airlineId.value)
  return runReport(employeeCount, `airlines/${airlineId.value}/employee-count/`, { date: date.value }, airline.name)
}
</script>

<template>
  <h1 class="text-h4 mb-4">Аналитика</h1>
  <p v-if="loading" class="mb-4">Загрузка справочников...</p>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>

  <v-card class="mb-4" max-width="800">
    <v-card-text>
      <h2 class="text-h6 mb-4">Самые востребованные модели на маршруте</h2>
      <v-select v-model="routeId" :items="routeOptions" label="Маршрут" />
      <v-btn color="primary" :disabled="!routeId" :loading="topModels.loading" @click="loadTopModels">Получить результат</v-btn>
      <v-alert v-if="topModels.errors.length" type="error" class="mt-4">
        <div v-for="error in topModels.errors" :key="error">{{ error }}</div>
      </v-alert>
      <div v-if="topModels.data" class="mt-4">
        <p><strong>Маршрут:</strong> {{ topModels.label }}</p>
        <p v-if="!topModels.data.length">На маршруте нет зарегистрированных рейсов.</p>
        <ul v-else class="ml-6">
          <li v-for="model in topModels.data" :key="model.id">
            {{ model.manufacturer }} {{ model.model_name }} — рейсов: {{ model.flight_count }}
          </li>
        </ul>
      </div>
    </v-card-text>
  </v-card>

  <v-card class="mb-4" max-width="800">
    <v-card-text>
      <h2 class="text-h6 mb-4">Маршруты с низкой заполняемостью</h2>
      <form @submit.prevent="loadUnderOccupied">
        <v-text-field v-model="threshold" label="Порог заполняемости, %" type="number" min="0" max="100" step="0.000001" required />
        <v-btn color="primary" type="submit" :loading="underOccupied.loading">Получить результат</v-btn>
      </form>
      <v-alert v-if="underOccupied.errors.length" type="error" class="mt-4">
        <div v-for="error in underOccupied.errors" :key="error">{{ error }}</div>
      </v-alert>
      <div v-if="underOccupied.data" class="mt-4">
        <p><strong>Порог:</strong> {{ underOccupied.label }}</p>
        <p v-if="!underOccupied.data.length">Маршрутов с заполняемостью ниже порога нет.</p>
        <ul v-else class="ml-6">
          <li v-for="route in underOccupied.data" :key="route.id">{{ routeName(route) }}</li>
        </ul>
      </div>
    </v-card-text>
  </v-card>

  <v-card class="mb-4" max-width="800">
    <v-card-text>
      <h2 class="text-h6 mb-4">Свободные места на рейсе</h2>
      <v-select v-model="flightId" :items="flightOptions" label="Рейс" />
      <v-btn color="primary" :disabled="!flightId" :loading="freeSeats.loading" @click="loadFreeSeats">Получить результат</v-btn>
      <v-alert v-if="freeSeats.errors.length" type="error" class="mt-4">
        <div v-for="error in freeSeats.errors" :key="error">{{ error }}</div>
      </v-alert>
      <div v-if="freeSeats.data" class="mt-4">
        <p><strong>Рейс:</strong> {{ freeSeats.label }}</p>
        <p>Вместимость: {{ freeSeats.data.seat_capacity }}</p>
        <p>Продано билетов: {{ freeSeats.data.tickets_sold }}</p>
        <p>Свободных мест: {{ freeSeats.data.free_seats }}</p>
        <p>{{ freeSeats.data.has_free_seats ? 'Свободные места есть.' : 'Свободных мест нет.' }}</p>
      </div>
    </v-card-text>
  </v-card>

  <v-card class="mb-4" max-width="800">
    <v-card-text>
      <h2 class="text-h6 mb-4">Самолёты в ремонте</h2>
      <v-btn color="primary" :loading="repairCount.loading" @click="runReport(repairCount, 'aircraft/repair-count/')">Получить результат</v-btn>
      <v-alert v-if="repairCount.errors.length" type="error" class="mt-4">
        <div v-for="error in repairCount.errors" :key="error">{{ error }}</div>
      </v-alert>
      <p v-if="repairCount.data" class="mt-4">Количество самолётов в ремонте: {{ repairCount.data.repair_count }}</p>
    </v-card-text>
  </v-card>

  <v-card class="mb-4" max-width="800">
    <v-card-text>
      <h2 class="text-h6 mb-4">Численность работников авиакомпании на дату</h2>
      <v-select v-model="airlineId" :items="airlines" item-title="name" item-value="id" label="Авиакомпания" />
      <v-text-field v-model="date" label="Дата" type="date" />
      <v-btn color="primary" :disabled="!airlineId || !date" :loading="employeeCount.loading" @click="loadEmployeeCount">Получить результат</v-btn>
      <v-alert v-if="employeeCount.errors.length" type="error" class="mt-4">
        <div v-for="error in employeeCount.errors" :key="error">{{ error }}</div>
      </v-alert>
      <div v-if="employeeCount.data" class="mt-4">
        <p><strong>Авиакомпания:</strong> {{ employeeCount.label }}</p>
        <p>Дата: {{ employeeCount.data.date }}</p>
        <p>Количество работников: {{ employeeCount.data.employee_count }}</p>
      </div>
    </v-card-text>
  </v-card>

  <v-card max-width="800">
    <v-card-text>
      <h2 class="text-h6 mb-4">Парк авиакомпании — владельца аэропорта</h2>
      <v-btn color="primary" :loading="ownerFleet.loading" @click="runReport(ownerFleet, 'reports/owner-fleet/')">Получить результат</v-btn>
      <v-alert v-if="ownerFleet.errors.length" type="error" class="mt-4">
        <div v-for="error in ownerFleet.errors" :key="error">{{ error }}</div>
      </v-alert>
      <div v-if="ownerFleet.data" class="mt-4">
        <p><strong>Владелец:</strong> {{ ownerFleet.data.airline_name }}</p>
        <p>Всего самолётов: {{ ownerFleet.data.total_aircraft }}</p>
        <p v-if="!ownerFleet.data.models.length">У владельца нет самолётов.</p>
        <ul v-else class="ml-6">
          <li v-for="model in ownerFleet.data.models" :key="model.id">
            {{ model.manufacturer }} {{ model.model_name }} — бортов: {{ model.aircraft_count }}
          </li>
        </ul>
      </div>
    </v-card-text>
  </v-card>
</template>
