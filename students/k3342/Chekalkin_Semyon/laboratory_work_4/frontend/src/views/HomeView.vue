<script setup>
import { session } from '../auth/session'
</script>

<template>
  <h1 class="text-h4 mb-4">Информационная система аэропорта</h1>
  <v-alert v-if="session.user && !session.user.is_staff" type="info" class="mb-4">
    Для доступа к данным аэропорта требуются права администратора.
  </v-alert>
  <p>Приложение для работы с рейсами, самолётами, экипажами и другими данными аэропорта.</p>
  <template v-if="session.user && session.user.is_staff">
    <p class="mt-4">Вы вошли как <strong>{{ session.user.username }}</strong>.</p>
    <ul class="ml-6 mt-4">
      <li>Рейсы: расписание, посадки и допуски экипажа.</li>
      <li>Справочники: аэропорты, маршруты, авиакомпании и самолёты.</li>
      <li>Работники: трудоустройства и состав экипажей.</li>
      <li>Аналитика: отчёты о рейсах, самолётах и работниках.</li>
    </ul>
  </template>
</template>
