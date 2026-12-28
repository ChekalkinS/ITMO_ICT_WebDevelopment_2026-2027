const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/'
export const TOKEN_STORAGE_KEY = 'airport_token'

export class ApiError extends Error {
  constructor(message, status = null, data = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

export async function apiRequest(path, { method = 'GET', body, token, params } = {}) {
  const url = new URL(path.replace(/^\/+/, ''), API_BASE_URL)
  if (params) {
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== null) url.searchParams.set(key, String(value))
    }
  }

  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const accessToken = token === undefined ? localStorage.getItem(TOKEN_STORAGE_KEY) : token
  if (accessToken) headers.Authorization = `Token ${accessToken}`

  let response
  try {
    response = await fetch(url, {
      method,
      headers,
      ...(body !== undefined ? { body: JSON.stringify(body) } : {}),
    })
  } catch {
    throw new ApiError('Не удалось связаться с сервером.')
  }

  const text = await response.text()
  let data = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = text
    }
  }
  if (!response.ok) {
    throw new ApiError('Сервер отклонил запрос.', response.status, data)
  }
  return data
}
