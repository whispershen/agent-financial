import { createRouter, createWebHistory } from 'vue-router'
import CompanyPortal from '../views/CompanyPortal.vue'
import RegulatorPortal from '../views/RegulatorPortal.vue'
import DataViewer from '../views/DataViewer.vue'

const routes = [
  { path: '/', redirect: '/company' },
  { path: '/company', name: 'Company', component: CompanyPortal },
  { path: '/regulator', name: 'Regulator', component: RegulatorPortal },
  { path: '/data', name: 'Data', component: DataViewer }
]

export default createRouter({
  history: createWebHistory(),
  routes
})
