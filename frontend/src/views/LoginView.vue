<template>
  <div class="login-container">
    <div class="login-bg">
      <div class="bg-shape shape1"></div>
      <div class="bg-shape shape2"></div>
      <div class="bg-shape shape3"></div>
    </div>
    
    <div class="login-card">
      <div class="login-header">
        <div class="logo-icon">
          <el-icon :size="48"><DataAnalysis /></el-icon>
        </div>
        <h1 class="title">智能财务分析系统</h1>
        <p class="subtitle">Multi-Agent Financial Analysis Platform</p>
      </div>

      <div class="entry-cards">
        <div
          v-for="entry in entries"
          :key="entry.role"
          class="entry-card"
          :class="{ active: selectedEntry === entry.role }"
          @click="selectEntry(entry)"
        >
          <div class="entry-icon" :style="{ background: entry.bgColor }">
            <el-icon :size="36" :color="entry.color"><component :is="entry.icon" /></el-icon>
          </div>
          <div class="entry-info">
            <h3 class="entry-title">{{ entry.title }}</h3>
            <p class="entry-subtitle">{{ entry.subtitle }}</p>
            <ul class="entry-features">
              <li v-for="feature in entry.features" :key="feature">{{ feature }}</li>
            </ul>
          </div>
          <div class="entry-indicator" v-if="selectedEntry === entry.role">
            <el-icon><Check /></el-icon>
          </div>
        </div>
      </div>

      <el-form
        ref="loginFormRef"
        :model="loginForm"
        :rules="loginRules"
        class="login-form"
        @submit.prevent="handleLogin"
      >
        <el-form-item prop="username">
          <el-input
            v-model="loginForm.username"
            placeholder="用户名"
            size="large"
          >
            <template #prefix>
              <el-icon><User /></el-icon>
            </template>
          </el-input>
        </el-form-item>
        
        <el-form-item prop="password">
          <el-input
            v-model="loginForm.password"
            type="password"
            placeholder="密码"
            size="large"
            show-password
            @keyup.enter="handleLogin"
          >
            <template #prefix>
              <el-icon><Lock /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item>
          <el-button
            type="primary"
            size="large"
            :loading="loginLoading"
            class="login-button"
            :style="selectedEntry === 'regulator' ? { background: 'linear-gradient(135deg, #dc2626 0%, #b91c1c 100%)' } : {}"
            @click="handleLogin"
          >
            登 录 入 口
          </el-button>
        </el-form-item>
      </el-form>

      <div class="demo-hint">
        <el-icon><InfoFilled /></el-icon>
        <span>演示账号：{{ selectedAccount.username }} / {{ selectedAccount.password }}</span>
      </div>
    </div>

    <div class="login-footer">
      <p>多智能体辩论系统 | 支持43家上市公司财报分析</p>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock, Check, DataAnalysis, Briefcase, Money, Setting, InfoFilled } from '@element-plus/icons-vue'
import { login } from '../api'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const loginFormRef = ref(null)
const loginLoading = ref(false)
const selectedEntry = ref('investor')

const entries = [
  {
    role: 'enterprise',
    icon: Briefcase,
    title: '企业管理者入口',
    subtitle: 'Executive Portal',
    bgColor: 'linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)',
    color: '#fff',
    features: ['上传财报PDF', '研发效率诊断', '竞品对标分析'],
    username: 'executive',
    password: '123456'
  },
  {
    role: 'investor',
    icon: Money,
    title: '投资者入口',
    subtitle: 'Investor Portal',
    bgColor: 'linear-gradient(135deg, #dc2626 0%, #b91c1c 100%)',
    color: '#fff',
    features: ['板块排名', '公司对比', '投资建议'],
    username: 'investor',
    password: '123456'
  },
  {
    role: 'regulator',
    icon: Setting,
    title: '监管机构入口',
    subtitle: 'Regulator Portal',
    bgColor: 'linear-gradient(135deg, #1e3a5f 0%, #0d2137 100%)',
    color: '#fff',
    features: ['风险扫描', '问询函生成', '合规审查'],
    username: 'regulator',
    password: '123456'
  }
]

const loginForm = reactive({
  username: 'investor',
  password: '123456'
})

const selectedAccount = computed(() => {
  const entry = entries.find(e => e.role === selectedEntry.value)
  return { username: entry?.username || 'investor', password: entry?.password || '123456' }
})

const loginRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' }
  ],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' }
  ]
}

const selectEntry = (entry) => {
  selectedEntry.value = entry.role
  loginForm.username = entry.username
  loginForm.password = entry.password
}

const handleLogin = async () => {
  if (!loginFormRef.value) return
  
  await loginFormRef.value.validate(async (valid) => {
    if (valid) {
      loginLoading.value = true
      try {
        const response = await login(loginForm)
        await authStore.setToken(response.data.access_token)
        await authStore.setUser(response.data.user)
        
        ElMessage.success('登录成功')
        
        const roleRoutes = {
          enterprise: '/executive',
          investor: '/investor',
          regulator: '/regulator'
        }
        router.push(roleRoutes[authStore.user?.role] || '/investor')
      } catch (error) {
        ElMessage.error(error.response?.data?.detail || '登录失败')
      } finally {
        loginLoading.value = false
      }
    }
  })
}
</script>

<style scoped>
.login-container {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0f2027 0%, #203a43 50%, #2c5364 100%);
  position: relative;
  overflow: hidden;
}

.login-bg {
  position: absolute;
  width: 100%;
  height: 100%;
  top: 0;
  left: 0;
  overflow: hidden;
}

.bg-shape {
  position: absolute;
  border-radius: 50%;
  background: linear-gradient(45deg, rgba(220, 38, 38, 0.1), rgba(59, 130, 246, 0.1));
  animation: float 20s infinite ease-in-out;
}

.shape1 {
  width: 600px;
  height: 600px;
  top: -200px;
  right: -100px;
  animation-delay: 0s;
}

.shape2 {
  width: 400px;
  height: 400px;
  bottom: -100px;
  left: -100px;
  animation-delay: -5s;
}

.shape3 {
  width: 300px;
  height: 300px;
  top: 50%;
  left: 50%;
  animation-delay: -10s;
}

@keyframes float {
  0%, 100% { transform: translate(0, 0) rotate(0deg); }
  25% { transform: translate(20px, -20px) rotate(5deg); }
  50% { transform: translate(0, -40px) rotate(0deg); }
  75% { transform: translate(-20px, -20px) rotate(-5deg); }
}

.login-card {
  width: 520px;
  background: rgba(255, 255, 255, 0.98);
  border-radius: 24px;
  padding: 40px;
  box-shadow: 0 25px 80px rgba(0, 0, 0, 0.4);
  backdrop-filter: blur(20px);
  position: relative;
  z-index: 10;
}

.login-header {
  text-align: center;
  margin-bottom: 32px;
}

.logo-icon {
  width: 80px;
  height: 80px;
  background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 16px;
  color: white;
  box-shadow: 0 10px 30px rgba(220, 38, 38, 0.3);
}

.title {
  font-size: 26px;
  font-weight: 700;
  color: #1a1a1a;
  margin: 0 0 8px 0;
}

.subtitle {
  font-size: 13px;
  color: #666;
  margin: 0;
  letter-spacing: 1px;
}

.entry-cards {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 24px;
}

.entry-card {
  padding: 16px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  user-select: none;
}

.entry-info {
  flex: 1;
  margin-left: 16px;
  user-select: none;
}

.entry-title {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
  margin: 0 0 4px 0;
  user-select: none;
}

.entry-subtitle {
  font-size: 11px;
  color: #888;
  margin: 0 0 8px 0;
  text-transform: uppercase;
  letter-spacing: 1px;
  user-select: none;
}

.entry-features {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.entry-features li {
  font-size: 12px;
  color: #666;
  background: #f3f4f6;
  padding: 3px 10px;
  border-radius: 4px;
  user-select: none;
}

.entry-card:hover {
  border-color: #dc2626;
  background: #fef2f2;
}

.entry-card.active {
  border-color: #dc2626;
  background: linear-gradient(135deg, rgba(220, 38, 38, 0.05) 0%, rgba(185, 28, 28, 0.05) 100%);
  box-shadow: 0 4px 20px rgba(220, 38, 38, 0.15);
}

.entry-icon {
  width: 60px;
  height: 60px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.entry-info {
  flex: 1;
  margin-left: 16px;
}

.entry-title {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a1a;
  margin: 0 0 4px 0;
}

.entry-subtitle {
  font-size: 11px;
  color: #888;
  margin: 0 0 8px 0;
  text-transform: uppercase;
  letter-spacing: 1px;
}

.entry-features {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  padding: 0;
  list-style: none;
}

.entry-features li {
  font-size: 12px;
  color: #666;
  background: #f3f4f6;
  padding: 3px 10px;
  border-radius: 4px;
}

.entry-indicator {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 24px;
  height: 24px;
  background: #dc2626;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.login-form {
  margin-top: 8px;
}

.login-form :deep(.el-input__wrapper) {
  padding: 4px 16px;
  border-radius: 12px;
}

.login-form :deep(.el-input__inner) {
  height: 44px;
  font-size: 15px;
}

.login-button {
  width: 100%;
  height: 50px;
  font-size: 16px;
  font-weight: 600;
  background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
  border: none;
  border-radius: 14px;
  transition: all 0.3s;
}

.login-button:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 25px rgba(220, 38, 38, 0.4);
}

.demo-hint {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  margin-top: 16px;
  padding: 12px;
  background: #fef3c7;
  border-radius: 10px;
  font-size: 13px;
  color: #92400e;
}

.demo-hint .el-icon {
  color: #f59e0b;
}

.login-footer {
  position: absolute;
  bottom: 20px;
  text-align: center;
  color: rgba(255, 255, 255, 0.5);
  font-size: 11px;
}

.login-footer p {
  margin: 0;
}
</style>
