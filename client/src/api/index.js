import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000
})

export const getMetrics = () => api.get('/metrics')
export const getIndustryAvg = () => api.get('/metrics/industry')
export const getCompanyMetrics = (name) => api.get(`/metrics/${encodeURIComponent(name)}`)
export const uploadPDF = (formData) => api.post('/upload', formData)
export const runDebate = (companyName, metrics) => api.post('/debate', { companyName, metrics })
export const scanCompanies = () => api.post('/scan')
export const investigateCompany = (metrics) => api.post('/investigate', { metrics })
export const generateInquiryLetter = (investigations) => api.post('/inquiry-letter', { investigations })
export const getStatus = () => api.get('/status')

export default api
