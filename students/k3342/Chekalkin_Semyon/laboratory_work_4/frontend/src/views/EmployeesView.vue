<script setup>
import { onMounted, ref } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'
import EmploymentList from '../components/EmploymentList.vue'

const employees = ref([])
const selected = ref(null)
const form = ref(null)
const loading = ref(true)
const saving = ref(false)
const errors = ref([])
const message = ref('')

function fullName(employee) {
  return [employee.last_name, employee.first_name, employee.patronymic].filter(Boolean).join(' ')
}

async function load() {
  employees.value = await apiRequest('employees/')
}

onMounted(async () => {
  try { await load() } catch (error) { errors.value = errorMessages(error) }
  finally { loading.value = false }
})

function create() {
  selected.value = null
  form.value = {
    last_name: '', first_name: '', patronymic: '', birth_date: '', education: '',
    work_experience_months: 0, passport_country: '', passport_series: '', passport_number: '',
  }
  errors.value = []
  message.value = ''
}

function select(employee) {
  selected.value = employee
  form.value = null
  errors.value = []
  message.value = ''
}

function edit() {
  form.value = { ...selected.value }
  delete form.value.id
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  const experience = Number(form.value.work_experience_months)
  if (form.value.work_experience_months === '' || form.value.work_experience_months === null ||
      !Number.isInteger(experience) || experience < 0) {
    errors.value = ['Стаж должен быть неотрицательным целым числом.']
    return
  }
  saving.value = true
  try {
    const body = {
      ...form.value,
      work_experience_months: experience,
      patronymic: form.value.patronymic || null,
      passport_series: form.value.passport_series || null,
    }
    const path = selected.value ? `employees/${selected.value.id}/` : 'employees/'
    const item = await apiRequest(path, { method: selected.value ? 'PATCH' : 'POST', body })
    await load()
    select(item)
    message.value = 'Данные работника сохранены.'
  } catch (error) { errors.value = errorMessages(error) }
  finally { saving.value = false }
}

async function remove() {
  if (!window.confirm('Удалить работника?')) return
  errors.value = []
  message.value = ''
  try {
    await apiRequest(`employees/${selected.value.id}/`, { method: 'DELETE' })
    selected.value = null
    await load()
    message.value = 'Работник удалён.'
  } catch (error) { errors.value = errorMessages(error) }
}
</script>

<template>
  <h1 class="text-h4 mb-4">Работники</h1>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <v-btn class="mb-4" color="primary" @click="create">Добавить работника</v-btn>
  <div class="record-layout">
    <div class="record-list">
      <p v-if="loading">Загрузка...</p>
      <p v-else-if="!employees.length && !errors.length">Работников пока нет.</p>
      <ul v-else class="mb-6 ml-6">
        <li v-for="employee in employees" :key="employee.id" class="mb-2">
          <a href="#" @click.prevent="select(employee)">{{ fullName(employee) }}</a>
        </li>
      </ul>
    </div>
    <div class="record-detail">

      <v-card v-if="form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ selected ? 'Изменить работника' : 'Новый работник' }}</h2>
          <form @submit.prevent="save">
            <v-text-field v-model="form.last_name" label="Фамилия" maxlength="100" required />
            <v-text-field v-model="form.first_name" label="Имя" maxlength="100" required />
            <v-text-field v-model="form.patronymic" label="Отчество" maxlength="100" />
            <v-text-field v-model="form.birth_date" label="Дата рождения" type="date" required />
            <v-text-field v-model="form.education" label="Образование" required />
            <v-text-field v-model="form.work_experience_months" label="Общий стаж, месяцев" type="number" min="0" step="1" required />
            <v-text-field v-model="form.passport_country" label="Страна выдачи паспорта" maxlength="100" required />
            <v-text-field v-model="form.passport_series" label="Серия паспорта" maxlength="32" />
            <v-text-field v-model="form.passport_number" label="Номер паспорта" maxlength="32" required />
            <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
            <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
          </form>
        </v-card-text>
      </v-card>

      <v-card v-if="selected && !form" max-width="700">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ fullName(selected) }}</h2>
          <p><strong>Дата рождения:</strong> {{ selected.birth_date }}</p>
          <p><strong>Образование:</strong> {{ selected.education }}</p>
          <p><strong>Общий стаж:</strong> {{ selected.work_experience_months }} мес.</p>
          <p><strong>Страна выдачи паспорта:</strong> {{ selected.passport_country }}</p>
          <p><strong>Серия паспорта:</strong> {{ selected.passport_series || 'Не указана' }}</p>
          <p><strong>Номер паспорта:</strong> {{ selected.passport_number }}</p>
          <v-btn class="mt-4 mr-2" @click="edit">Изменить</v-btn>
          <v-btn class="mt-4" color="error" @click="remove">Удалить</v-btn>
          <EmploymentList :key="selected.id" :employee-id="selected.id" />
        </v-card-text>
      </v-card>
    </div>
  </div>
</template>
