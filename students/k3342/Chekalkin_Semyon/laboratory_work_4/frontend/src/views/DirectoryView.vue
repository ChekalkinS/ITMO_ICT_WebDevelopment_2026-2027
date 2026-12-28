<script setup>
import { computed, ref, watch } from 'vue'
import { apiRequest } from '../api/client'
import { errorMessages } from '../auth/session'

const props = defineProps({ kind: { type: String, required: true } })

const directories = {
  airports: {
    title: 'Аэропорты', endpoint: 'airports',
    fields: [
      { key: 'name', label: 'Название', maxlength: 150 },
      { key: 'city', label: 'Город', maxlength: 120 },
      { key: 'country', label: 'Страна', maxlength: 100 },
    ],
  },
  models: {
    title: 'Модели самолётов', endpoint: 'aircraft-models',
    fields: [
      { key: 'manufacturer', label: 'Производитель', maxlength: 100 },
      { key: 'model_name', label: 'Модель', maxlength: 80 },
      { key: 'description', label: 'Описание' },
    ],
  },
  airlines: {
    title: 'Авиакомпании', endpoint: 'airlines',
    fields: [{ key: 'name', label: 'Название', maxlength: 150 }],
  },
}

const directory = computed(() => directories[props.kind])
const items = ref([])
const selected = ref(null)
const form = ref(null)
const editingId = ref(null)
const loading = ref(false)
const saving = ref(false)
const errors = ref([])
const message = ref('')
const employees = ref([])
const employeesLoaded = ref(false)
const employeeDate = ref('')
const employeeCount = ref(null)

function showError(error) {
  errors.value = errorMessages(error)
}

async function load() {
  loading.value = true
  errors.value = []
  try {
    items.value = await apiRequest(`${directory.value.endpoint}/`)
  } catch (error) {
    showError(error)
  } finally {
    loading.value = false
  }
}

watch(() => props.kind, () => {
  selected.value = null
  form.value = null
  message.value = ''
  employeeCount.value = null
  load()
}, { immediate: true })

function create() {
  selected.value = null
  editingId.value = null
  form.value = Object.fromEntries(directory.value.fields.map(field => [field.key, '']))
  errors.value = []
  message.value = ''
}

function edit(item) {
  editingId.value = item.id
  form.value = Object.fromEntries(directory.value.fields.map(field => [field.key, item[field.key]]))
  errors.value = []
  message.value = ''
}

async function save() {
  errors.value = []
  if (directory.value.fields.some(field => !form.value[field.key].trim())) {
    errors.value = ['Заполните все поля.']
    return
  }
  saving.value = true
  try {
    const path = editingId.value ? `${directory.value.endpoint}/${editingId.value}/` : `${directory.value.endpoint}/`
    const item = await apiRequest(path, { method: editingId.value ? 'PATCH' : 'POST', body: form.value })
    form.value = null
    await load()
    await select(item)
    message.value = 'Данные сохранены.'
  } catch (error) {
    showError(error)
  } finally {
    saving.value = false
  }
}

async function select(item) {
  selected.value = item
  form.value = null
  errors.value = []
  message.value = ''
  employees.value = []
  employeesLoaded.value = false
  employeeCount.value = null
  if (props.kind !== 'airlines') return
  try {
    const [employments, allEmployees] = await Promise.all([
      apiRequest('employments/'), apiRequest('employees/'),
    ])
    employees.value = employments.filter(record => record.airline === item.id).map(record => ({
      ...record,
      person: allEmployees.find(person => person.id === record.employee),
    }))
    employeesLoaded.value = true
  } catch (error) {
    showError(error)
  }
}

async function remove(item) {
  if (!window.confirm('Удалить эту запись?')) return
  errors.value = []
  try {
    await apiRequest(`${directory.value.endpoint}/${item.id}/`, { method: 'DELETE' })
    selected.value = null
    form.value = null
    await load()
    message.value = 'Запись удалена.'
  } catch (error) {
    showError(error)
  }
}

async function setOwner() {
  if (!window.confirm('Назначить эту авиакомпанию владельцем аэропорта?')) return
  errors.value = []
  try {
    const item = await apiRequest(`airlines/${selected.value.id}/set-owner/`, { method: 'POST' })
    await load()
    await select(item)
    message.value = 'Владелец аэропорта назначен.'
  } catch (error) {
    showError(error)
  }
}

async function countEmployees() {
  errors.value = []
  employeeCount.value = null
  if (!employeeDate.value) {
    errors.value = ['Выберите дату.']
    return
  }
  try {
    const result = await apiRequest(`airlines/${selected.value.id}/employee-count/`, {
      params: { date: employeeDate.value },
    })
    employeeCount.value = result.employee_count
  } catch (error) {
    showError(error)
  }
}
</script>

<template>
  <h1 class="text-h4 mb-4">{{ directory.title }}</h1>
  <v-alert v-if="errors.length" type="error" class="mb-4">
    <div v-for="error in errors" :key="error">{{ error }}</div>
  </v-alert>
  <v-alert v-if="message" type="success" class="mb-4">{{ message }}</v-alert>
  <v-btn color="primary" class="mb-4" @click="create">Добавить</v-btn>
  <div class="record-layout">
    <div class="record-list">
      <p v-if="kind === 'airlines' && !loading && !errors.length && !items.some(item => item.is_airport_owner)" class="mb-4">
        Владелец аэропорта не назначен.
      </p>
      <p v-if="loading">Загрузка...</p>
      <p v-else-if="!items.length && !errors.length">Записей пока нет.</p>
      <ul v-else class="mb-6 ml-6">
        <li v-for="item in items" :key="item.id" class="mb-2">
          <a href="#" @click.prevent="select(item)">
            {{ directory.fields.map(field => item[field.key]).join(' — ') }}
          </a>
          <span v-if="kind === 'airlines' && item.is_airport_owner"> — владелец аэропорта</span>
        </li>
      </ul>
    </div>
    <div class="record-detail">

      <v-card v-if="form" max-width="600" class="mb-6">
        <v-card-text>
          <h2 class="text-h6 mb-4">{{ editingId ? 'Изменить запись' : 'Новая запись' }}</h2>
          <form @submit.prevent="save">
            <v-text-field v-for="field in directory.fields" :key="field.key" v-model="form[field.key]"
              :label="field.label" :maxlength="field.maxlength" required />
            <v-btn type="submit" color="primary" :loading="saving">Сохранить</v-btn>
            <v-btn class="ml-2" @click="form = null">Отмена</v-btn>
          </form>
        </v-card-text>
      </v-card>

      <v-card v-if="selected && !form" max-width="600">
        <v-card-text>
          <h2 class="text-h6 mb-4">Карточка</h2>
          <p v-for="field in directory.fields" :key="field.key">
            <strong>{{ field.label }}:</strong> {{ selected[field.key] }}
          </p>
          <p v-if="kind === 'airlines'">
            <strong>Владелец аэропорта:</strong> {{ selected.is_airport_owner ? 'Да' : 'Нет' }}
          </p>
          <div class="mt-4">
            <v-btn class="mr-2 mb-2" @click="edit(selected)">Изменить</v-btn>
            <v-btn class="mr-2 mb-2" color="error" @click="remove(selected)">Удалить</v-btn>
            <v-btn v-if="kind === 'airlines' && !selected.is_airport_owner" class="mb-2" @click="setOwner">
              Назначить владельцем
            </v-btn>
          </div>
          <template v-if="kind === 'airlines'">
            <h3 class="text-h6 mt-4">Работники по записям о трудоустройстве</h3>
            <p v-if="employeesLoaded && !employees.length">Записей о трудоустройстве нет.</p>
            <ul v-if="employeesLoaded && employees.length" class="ml-6">
              <li v-for="record in employees" :key="record.id">
                {{ record.person ? `${record.person.last_name} ${record.person.first_name} ${record.person.patronymic || ''}` : `Работник ${record.employee}` }}:
                {{ record.hired_on }} — {{ record.ended_on || 'по настоящее время' }}
              </li>
            </ul>
            <h3 class="text-h6 mt-4">Численность работников на дату</h3>
            <v-text-field v-model="employeeDate" label="Дата" type="date" />
            <v-btn @click="countEmployees">Рассчитать</v-btn>
            <p v-if="employeeCount !== null" class="mt-2">Количество работников: {{ employeeCount }}</p>
          </template>
        </v-card-text>
      </v-card>
    </div>
  </div>
</template>
