<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import { roleName } from '../utils/crewRoles'

const props = defineProps({ flightId: { type: Number, required: true } })
const emit = defineEmits(['updated'])
const assignments = ref([])
const employees = ref([])
const editing = ref(null)
const newStatus = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')

const statuses = [
  { title: 'Ожидает решения', value: 'pending' },
  { title: 'Допущен', value: 'cleared' },
  { title: 'Не допущен', value: 'denied' },
]

function employeeName(id) {
  const employee = employees.value.find(item => item.id === id)
  return employee ? [employee.last_name, employee.first_name, employee.patronymic].filter(Boolean).join(' ') : `Работник ${id}`
}

function statusName(status) {
  return statuses.find(item => item.value === status)?.title || status
}

onMounted(async () => {
  try {
    const records = await apiRequest('flight-crew-assignments/')
    employees.value = await apiRequest('employees/')
    assignments.value = records.filter(record => record.flight === props.flightId)
  } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function edit(item) {
  editing.value = item
  newStatus.value = item.clearance_status
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  if (!newStatus.value) {
    errors.value = ['Выберите статус допуска.']
    return
  }
  saving.value = true
  try {
    const updated = await apiRequest(`flight-crew-assignments/${editing.value.id}/`, {
      method: 'PATCH', body: { clearance_status: newStatus.value },
    })
    assignments.value = assignments.value.map(item => item.id === updated.id ? updated : item)
    editing.value = null
    emit('updated', props.flightId)
    message.value = 'Статус допуска сохранён.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}
</script>

<template>
  <h3 class="text-h6 mt-6 mb-4">Назначения работников на рейс</h3>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <p v-if="loading">Загрузка...</p>
  <p v-else-if="!assignments.length && !errors.length">На рейс не назначено работников.</p>
  <ul v-else class="ml-6 mb-4">
    <li v-for="item in assignments" :key="item.id" class="mb-4">
      <p>{{ employeeName(item.employee) }} — {{ roleName(item.role) }}</p>
      <p>Допуск: {{ statusName(item.clearance_status) }}</p>
      <v-btn class="mt-2" size="small" @click="edit(item)">Изменить допуск</v-btn>
    </li>
  </ul>
  <form v-if="editing" @submit.prevent="save">
    <h4 class="text-subtitle-1 mb-4">Допуск: {{ employeeName(editing.employee) }}</h4>
    <v-select v-model="newStatus" :items="statuses" label="Статус допуска" />
    <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
    <v-btn class="ml-2" @click="editing = null">Отмена</v-btn>
  </form>
</template>
