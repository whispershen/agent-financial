import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import LoginView from '../views/LoginView.vue'
import ExecutiveView from '../views/ExecutiveView.vue'
import InvestorView from '../views/InvestorView.vue'
import RegulatorView from '../views/RegulatorView.vue'

const routes = [
  {
    path: '/',
    redirect: '/login'
  },
  {
    path: '/login',
    name: 'Login',
    component: LoginView,
    meta: { requiresAuth: false }
  },
  {
    path: '/executive',
    name: 'Executive',
    component: ExecutiveView,
    meta: { requiresAuth: true, roles: ['enterprise', 'admin'], userType: 'executive' }
  },
  {
    path: '/investor',
    name: 'Investor',
    component: InvestorView,
    meta: { requiresAuth: true, roles: ['investor', 'admin'], userType: 'investor' }
  },
  {
    path: '/regulator',
    name: 'Regulator',
    component: RegulatorView,
    meta: { requiresAuth: true, roles: ['regulator', 'admin'], userType: 'regulator' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore()
  const requiresAuth = to.matched.some(record => record.meta.requiresAuth !== false)
  const allowedRoles = to.matched.reduce((acc, record) => {
    if (record.meta.roles) {
      acc.push(...record.meta.roles)
    }
    return acc
  }, [])

  if (requiresAuth && !authStore.isLoggedIn) {
    next({
      path: '/login',
      query: { redirect: to.fullPath }
    })
  } else if (to.path === '/login' && authStore.isLoggedIn) {
    const roleRoutes = {
      enterprise: '/executive',
      investor: '/investor',
      regulator: '/regulator'
    }
    next(roleRoutes[authStore.user?.role] || '/investor')
  } else if (requiresAuth && allowedRoles.length > 0) {
    if (allowedRoles.includes(authStore.user?.role)) {
      next()
    } else {
      next('/')
    }
  } else {
    next()
  }
})

export default router
