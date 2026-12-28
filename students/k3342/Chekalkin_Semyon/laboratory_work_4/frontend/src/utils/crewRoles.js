export const roles = [
  { title: 'Командир', value: 'captain' },
  { title: 'Второй пилот', value: 'first_officer' },
  { title: 'Штурман', value: 'navigator' },
  { title: 'Бортпроводник', value: 'flight_attendant' },
]

export function roleName(role) {
  return roles.find(item => item.value === role)?.title || role
}
