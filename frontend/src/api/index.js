import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 120000
})

api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export const login = (data) => {
  return api.post('/auth/login', data)
}

export const register = (data) => {
  return api.post('/auth/register', data)
}

export const getCurrentUser = () => {
  return api.get('/auth/me')
}

export const analyzeRdWaste = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/analyze/rd-waste', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export const analyzeBenchmark = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/analyze/benchmark', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export const riskScan = () => {
  return api.post('/risk-scan')
}

export const askQuestion = (question) => {
  return api.post('/rag-query', { question })
}

export const getCompanies = () => {
  return api.get('/companies')
}

export const getIndustryAverage = () => {
  return api.get('/industry-average')
}

export const getCompanyMetrics = (companyName) => {
  return api.get(`/company/${encodeURIComponent(companyName)}`)
}

export const agentQuery = (data) => {
  return api.post('/agent-query', data)
}

export const parsePdf = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/parse-pdf', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

export default api
