<template>
  <div class="app-container">
    <el-container>
      <el-aside width="200px">
        <div class="logo">
          <h3>🏢 财务诊断</h3>
        </div>
        <el-menu :default-active="$route.path" router>
          <el-menu-item index="/company">
            <span>企业入口</span>
          </el-menu-item>
          <el-menu-item index="/regulator">
            <span>监管入口</span>
          </el-menu-item>
          <el-menu-item index="/data">
            <span>数据概览</span>
          </el-menu-item>
        </el-menu>
        <div class="info-panel">
          <el-tag type="info" size="small">RAG工作流</el-tag>
          <ul>
            <li>1. PDF解析入库</li>
            <li>2. 字段提取存储</li>
            <li>3. 智能体辩论</li>
          </ul>
        </div>
      </el-aside>
      
      <el-container>
        <el-header>
          <h2>科技企业运营诊断与风险监控系统</h2>
          <span class="subtitle">基于辩论式多智能体的财务风险分析</span>
        </el-header>
        <el-main>
          <router-view />
        </el-main>
      </el-container>
    </el-container>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { getStatus } from './api'

onMounted(async () => {
  try {
    const res = await getStatus()
    console.log('System status:', res.data)
  } catch (e) {
    console.error('API connection failed')
  }
})
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: 'Helvetica Neue', Arial, sans-serif; }

.app-container { height: 100vh; }
.el-container { height: 100%; }

.el-aside {
  background: #001529;
  color: white;
}
.logo {
  padding: 20px;
  text-align: center;
  border-bottom: 1px solid #333;
}
.logo h3 { color: #409EFF; }

.el-menu {
  border: none;
  background: transparent;
}
.el-menu-item {
  color: #ccc;
}
.el-menu-item:hover, .el-menu-item.is-active {
  background: #003a70 !important;
  color: white !important;
}

.info-panel {
  padding: 20px;
  font-size: 12px;
  color: #888;
}
.info-panel ul {
  margin-top: 10px;
  padding-left: 15px;
}
.info-panel li {
  margin: 5px 0;
}

.el-header {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e4e7ed;
}
.el-header h2 { font-size: 18px; color: #333; }
.subtitle { color: #999; font-size: 12px; }

.el-main {
  background: #f5f7fa;
  padding: 20px;
}
</style>
