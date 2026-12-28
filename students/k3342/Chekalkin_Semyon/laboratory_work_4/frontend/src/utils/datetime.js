export function utcInput(value) {
  return new Date(value).toISOString().replace(/(\.000)?Z$/, '')
}

export function toUtcIso(value) {
  // datetime-local хранит дату и время без часового пояса; в наших формах это UTC.
  return new Date(`${value}Z`).toISOString()
}

export function formatUtc(value) {
  return `${utcInput(value).replace('T', ' ')} UTC`
}
