<script setup>
import { computed, onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import { roles, roleName } from '../utils/crewRoles'

const props = defineProps({ crewId: { type: Number, required: true } })
const members = ref([])
const employees = ref([])
const form = ref(null)
const editingId = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')

const employeeOptions = computed(() => employees.value.map(employee => ({
  title: [employee.last_name, employee.first_name, employee.patronymic].filter(Boolean).join(' '),
  value: employee.id,
})))

function employeeName(id) {
  return employeeOptions.value.find(employee => employee.value === id)?.title || `Работник ${id}`
}

async function load() {
  const records = await apiRequest('crew-memberships/')
  members.value = records.filter(record => record.crew === props.crewId)
}

onMounted(async () => {
  try {
    employees.value = await apiRequest('employees/')
    await load()
  } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  editingId.value = null
  form.value = { employee: null, role: null }
  errors.value = []
  message.value = ''
}

function edit(item) {
  editingId.value = item.id
  form.value = { employee: item.employee, role: item.role }
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  if (!form.value.employee || !form.value.role) {
    errors.value = ['Выберите работника и роль.']
    return
  }
  saving.value = true
  try {
    if (editingId.value) {
      await apiRequest(`crew-memberships/${editingId.value}/`, {
        method: 'PATCH', body: { role: form.value.role },
      })
    } else {
      await apiRequest('crew-memberships/', {
        method: 'POST', body: { crew: props.crewId, ...form.value },
      })
    }
    form.value = null
    await load()
    message.value = 'Состав экипажа сохранён.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove(item) {
  if (!window.confirm('Удалить работника из экипажа?')) return
  errors.value = []
  message.value = ''
  try {
    await apiRequest(`crew-memberships/${item.id}/`, { method: 'DELETE' })
    if (editingId.value === item.id) form.value = null
    await load()
    message.value = 'Работник удалён из экипажа.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h3 class="text-h6 mt-6 mb-4">Текущий состав экипажа</h3>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <p v-if="loading">Загрузка...</p>
  <p v-else-if="!members.length && !errors.length">В экипаже пока нет работников.</p>
  <ul v-else class="ml-6 mb-4">
    <li v-for="item in members" :key="item.id" class="mb-4">
      <p>{{ employeeName(item.employee) }} — {{ roleName(item.role) }}</p>
      <v-btn class="mr-2 mt-2" size="small" @click="edit(item)">Изменить роль</v-btn>
      <v-btn class="mt-2" size="small" color="error" @click="remove(item)">Удалить из состава</v-btn>
    </li>
  </ul>
  <v-btn color="primary" class="mt-2 mb-4" @click="create">Добавить работника</v-btn>
  <form v-if="form" @submit.prevent="save">
    <h4 class="text-subtitle-1 mb-4">{{ editingId ? 'Изменить роль' : 'Добавить в экипаж' }}</h4>
    <p v-if="!employees.length" class="mb-4">Сначала добавьте работника в разделе «Работники».</p>
    <v-select v-model="form.employee" :items="employeeOptions" label="Работник" :disabled="editingId !== null" />
    <v-select v-model="form.role" :items="roles" label="Роль" />
    <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
    <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
  </form>
</template>
