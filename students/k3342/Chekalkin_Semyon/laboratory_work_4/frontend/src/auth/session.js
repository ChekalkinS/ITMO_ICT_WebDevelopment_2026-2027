import { reactive } from 'vue'
import { apiRequest, TOKEN_STORAGE_KEY } from '../api/client'

export const session = reactive({ user: null, ready: false })

export async function restoreSession() {
  if (!localStorage.getItem(TOKEN_STORAGE_KEY)) {
    session.ready = true
    return
  }
  try {
    session.user = await apiRequest('auth/users/me/')
  } catch (error) {
    if (error.status === 401 || error.status === 403) localStorage.removeItem(TOKEN_STORAGE_KEY)
    else throw error
  } finally {
    session.ready = true
  }
}

export async function login(username, password) {
  const data = await apiRequest('auth/token/login/', {
    method: 'POST', body: { username, password }, token: null,
  })
  localStorage.setItem(TOKEN_STORAGE_KEY, data.auth_token)
  try {
    session.user = await apiRequest('auth/users/me/')
  } catch (error) {
    localStorage.removeItem(TOKEN_STORAGE_KEY)
    throw error
  }
}

export async function logout() {
  await apiRequest('auth/token/logout/', { method: 'POST' })
  localStorage.removeItem(TOKEN_STORAGE_KEY)
  session.user = null
}

export function register(username, password) {
  return apiRequest('auth/users/', { method: 'POST', body: { username, password }, token: null })
}

export function errorMessages(error) {
  if (!error.data || typeof error.data !== 'object') return [error.message]
  return Object.entries(error.data).flatMap(([field, messages]) => {
    const label = {
      username: 'Имя пользователя',
      password: 'Пароль',
      new_username: 'Новое имя пользователя',
      current_password: 'Текущий пароль',
      new_password: 'Новый пароль',
      origin_airport: 'Аэропорт отправления',
      destination_airport: 'Аэропорт назначения',
      registration_number: 'Бортовой номер',
      airline: 'Авиакомпания',
      aircraft_model: 'Модель самолёта',
      seat_capacity: 'Вместимость',
      cruise_speed_kmh: 'Крейсерская скорость',
      last_name: 'Фамилия',
      first_name: 'Имя',
      patronymic: 'Отчество',
      birth_date: 'Дата рождения',
      education: 'Образование',
      work_experience_months: 'Стаж в месяцах',
      passport_country: 'Страна выдачи паспорта',
      passport_series: 'Серия паспорта',
      passport_number: 'Номер паспорта',
      hired_on: 'Дата приёма',
      ended_on: 'Дата окончания',
      employee: 'Работник',
      crew: 'Экипаж',
      role: 'Роль',
      route: 'Маршрут',
      aircraft: 'Самолёт',
      flight_number: 'Номер рейса',
      distance_km: 'Расстояние',
      departure_at: 'Время вылета',
      arrival_at: 'Время прибытия',
      tickets_sold: 'Проданные билеты',
      transit_stops: 'Транзитные посадки',
      airport: 'Аэропорт',
      sequence_number: 'Порядковый номер',
      clearance_status: 'Статус допуска',
      threshold: 'Порог заполняемости',
      date: 'Дата',
      non_field_errors: 'Ошибка',
      detail: 'Ошибка',
    }[field] || field
    return (Array.isArray(messages) ? messages : [messages]).map(message => `${label}: ${message}`)
  })
}
