import axios from 'axios'
const api = axios.create({ baseURL: '/' }) // Vite proxy handles /api

export async function ingest(payload) {
  const { data } = await api.post('/api/ingest', payload)
  return data
}

export async function getTask(taskId) {
  const { data } = await api.get(`/api/task/${taskId}`)
  return data
}

export default api
