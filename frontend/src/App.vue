<template>
  <el-container class="app-container" v-if="authStore.isLoggedIn">
    <el-header class="app-header">
      <div class="header-content">
        <div class="logo" @click="router.push('/')">
          <el-icon size="24"><DataAnalysis /></el-icon>
          <span class="logo-text">智能财务分析系统</span>
        </div>
        
        <el-menu
          mode="horizontal"
          :default-active="activeIndex"
          @select="handleMenuSelect"
          class="header-menu"
          :ellipsis="false"
        >
          <el-menu-item index="/executive">
            <el-icon><Briefcase /></el-icon>
            <span>企业高管</span>
          </el-menu-item>
          <el-menu-item index="/investor">
            <el-icon><Money /></el-icon>
            <span>投资者</span>
          </el-menu-item>
          <el-menu-item index="/regulator">
            <el-icon><Setting /></el-icon>
            <span>监管机构</span>
          </el-menu-item>
        </el-menu>

        <div class="header-right">
          <el-dropdown @command="handleUserCommand" trigger="click">
            <div class="user-info">
              <el-avatar :size="36" class="user-avatar" :style="avatarStyle">
                {{ authStore.user?.username?.charAt(0).toUpperCase() }}
              </el-avatar>
              <div class="user-details">
                <span class="user-name">{{ authStore.user?.full_name || authStore.user?.username }}</span>
                <span class="user-role">{{ roleText }}</span>
              </div>
              <el-icon class="dropdown-icon"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="profile">
                  <el-icon><User /></el-icon>个人中心
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </el-header>
    <el-main class="app-main">
      <router-view />
    </el-main>
  </el-container>
  <router-view v-else />
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useAuthStore } from './stores/auth'
import { 
  Briefcase, Money, Setting, DataAnalysis, 
  User, ArrowDown, SwitchButton
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const activeIndex = computed(() => route.path)

const roleText = computed(() => {
  const roles = {
    enterprise: '企业高管',
    investor: '投资者',
    regulator: '监管机构'
  }
  return roles[authStore.user?.role] || '用户'
})

const avatarStyle = computed(() => {
  const styles = {
    enterprise: 'background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%)',
    investor: 'background: linear-gradient(135deg, #10b981 0%, #059669 100%)',
    regulator: 'background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%)'
  }
  return styles[authStore.user?.role] || ''
})

const handleMenuSelect = (index) => {
  router.push(index)
}

const handleUserCommand = (command) => {
  if (command === 'logout') {
    ElMessageBox.confirm('确定要退出登录吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      authStore.logout()
      ElMessage.success('已退出登录')
      router.push('/login')
    }).catch(() => {})
  } else if (command === 'profile') {
    ElMessage.info('个人中心功能开发中')
  }
}
</script>

<style scoped>
.app-container {
  min-height: 100vh;
  flex-direction: column;
  background: #f0f2f5;
}

.app-header {
  background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.15);
  padding: 0;
  height: 60px;
  display: flex;
  align-items: center;
  position: sticky;
  top: 0;
  z-index: 1000;
}

.header-content {
  width: 100%;
  max-width: 1600px;
  margin: 0 auto;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  transition: opacity 0.3s;
}

.logo:hover {
  opacity: 0.9;
}

.logo .el-icon {
  color: #dc2626;
  padding: 6px;
  background: rgba(220, 38, 38, 0.15);
  border-radius: 8px;
}

.logo-text {
  font-size: 18px;
  font-weight: 700;
  color: #fff;
  letter-spacing: 1px;
}

.header-menu {
  border-bottom: none;
  background: transparent;
}

.header-menu :deep(.el-menu-item) {
  color: rgba(255, 255, 255, 0.8);
  font-weight: 500;
  height: 60px;
  line-height: 60px;
  border-bottom: 3px solid transparent;
  transition: all 0.3s;
  padding: 0 20px;
}

.header-menu :deep(.el-menu-item:hover),
.header-menu :deep(.el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.1);
  color: #fff;
  border-bottom-color: #dc2626;
}

.header-menu :deep(.el-menu-item .el-icon) {
  margin-right: 6px;
}

.header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 12px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.3s;
}

.user-info:hover {
  background: rgba(255, 255, 255, 0.1);
}

.user-avatar {
  font-weight: 600;
}

.user-details {
  display: flex;
  flex-direction: column;
}

.user-name {
  font-size: 14px;
  font-weight: 600;
  color: #fff;
  line-height: 1.3;
}

.user-role {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.7);
}

.dropdown-icon {
  color: rgba(255, 255, 255, 0.7);
  margin-left: 4px;
}

.app-main {
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
  padding: 24px;
  min-height: calc(100vh - 60px);
}
</style>
