<template>
  <div class="regulator-container">
    <div class="welcome-banner">
      <div class="banner-content">
        <h1>⚖️ 监管机构工作台</h1>
        <p>智能风险监控 · 多智能体合规审查系统</p>
      </div>
      <div class="banner-stats">
        <div class="stat-item">
          <span class="stat-value danger">{{ riskStats.high }}</span>
          <span class="stat-label">高风险</span>
        </div>
        <div class="stat-item">
          <span class="stat-value warning">{{ riskStats.medium }}</span>
          <span class="stat-label">中风险</span>
        </div>
        <div class="stat-item">
          <span class="stat-value success">{{ riskStats.low }}</span>
          <span class="stat-label">低风险</span>
        </div>
      </div>
    </div>

    <div class="main-content">
      <!-- 左侧面板 -->
      <div class="left-panel">
        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>📎 上传财报PDF</span>
            </div>
          </template>
          <el-upload
            drag
            :action="uploadUrl"
            :headers="uploadHeaders"
            :on-success="handleUploadSuccess"
            :on-error="handleUploadError"
            accept=".pdf"
            :show-file-list="false"
          >
            <el-icon class="upload-icon"><UploadFilled /></el-icon>
            <div class="upload-text">
              <span>拖拽PDF到此处上传</span>
            </div>
          </el-upload>
          <div v-if="uploadedFile" class="uploaded-file">
            <el-icon><Document /></el-icon>
            <span>{{ uploadedFile }}</span>
          </div>
        </el-card>

        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>🔍 风险扫描</span>
            </div>
          </template>
          <el-select
            v-model="selectedCompany"
            filterable
            placeholder="选择公司..."
            size="large"
            class="company-select"
          >
            <el-option
              v-for="company in companies"
              :key="company"
              :label="company"
              :value="company"
            />
          </el-select>
          <el-button 
            type="danger" 
            size="large"
            @click="startRiskScan"
            :loading="analyzing"
            class="scan-btn"
          >
            开始风险扫描
          </el-button>
        </el-card>

        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>⚠️ 风险企业列表</span>
            </div>
          </template>
          <div class="risk-list">
            <div
              v-for="company in highRiskCompanies"
              :key="company.name"
              class="risk-item"
              @click="selectRiskCompany(company)"
            >
              <div class="risk-indicator" :style="{ background: company.color }"></div>
              <div class="risk-info">
                <span class="risk-name">{{ company.name }}</span>
                <span class="risk-reason">{{ company.reason }}</span>
              </div>
              <div class="risk-score">{{ company.score }}</div>
            </div>
          </div>
        </el-card>

        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>📋 快捷操作</span>
            </div>
          </template>
          <el-button type="danger" @click="generateInquiryLetter" class="inquiry-btn">
            <el-icon><Document /></el-icon>
            生成问询函
          </el-button>
        </el-card>
      </div>

      <!-- 中央面板 - 智能问答（上方） -->
      <div class="center-panel">
        <el-card class="panel-card chat-card">
          <template #header>
            <div class="card-header">
              <span>💬 智能问答</span>
            </div>
          </template>
          <div class="chat-messages" ref="chatContainer">
            <div
              v-for="(msg, index) in chatMessages"
              :key="index"
              :class="['chat-message', msg.role]"
            >
              <div class="message-content" v-html="renderMarkdown(msg.content)"></div>
            </div>
            <div v-if="analyzing" class="chat-message assistant analyzing">
              <div class="analyzing-content">
                <div class="thinking-dots">
                  <span></span><span></span><span></span>
                </div>
                <div class="thinking-steps">
                  <div class="step" :class="{ active: analyzeStep >= 1 }">
                    <span class="step-icon">📊</span> 财务分析
                  </div>
                  <div class="step" :class="{ active: analyzeStep >= 2 }">
                    <span class="step-icon">🛡️</span> 风险评估
                  </div>
                  <div class="step" :class="{ active: analyzeStep >= 3 }">
                    <span class="step-icon">⚖️</span> 综合判决
                  </div>
                </div>
                <div class="thinking-status">{{ analyzingStatus }}</div>
              </div>
            </div>
          </div>
          <div class="chat-input">
            <el-input
              v-model="chatInput"
              placeholder="问：这家公司需要发问询函吗？"
              size="large"
              @keyup.enter="sendChat"
            >
              <template #append>
                <el-button 
                  @click="sendChat" 
                  :disabled="!chatInput.trim() || analyzing"
                  :class="{ 'send-btn-active': chatInput.trim() }"
                >
                  <el-icon><Promotion /></el-icon>
                </el-button>
              </template>
            </el-input>
          </div>
        </el-card>

        <!-- 辩论室（下方） -->
        <el-card class="panel-card debate-card">
          <template #header>
            <div class="card-header">
              <span>🤖 多智能体辩论室</span>
              <el-tag v-if="selectedCompany" type="danger">{{ selectedCompany }}</el-tag>
            </div>
          </template>
          
          <div v-if="debateLoading" class="debate-loading">
            <div class="debate-loading-header">多智能体辩论中...</div>
            <div class="debate-agents-loading">
              <div class="agent-loading bull" :class="{ active: debateAgentStep >= 1 }">
                <div class="agent-loading-icon">📊</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">财务分析体</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 1 ? '分析完成' : '正在分析财务数据...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 1"><div class="progress-bar"></div></div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>
              <div class="agent-loading bear" :class="{ active: debateAgentStep >= 2 }">
                <div class="agent-loading-icon">🛡️</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">风险评估体</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 2 ? '分析完成' : '正在评估风险因素...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 2"><div class="progress-bar"></div></div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>
              <div class="agent-loading judge" :class="{ active: debateAgentStep >= 3 }">
                <div class="agent-loading-icon">⚖️</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">裁判</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 3 ? '判决完成' : '正在综合评估...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 3"><div class="progress-bar"></div></div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>
            </div>
          </div>

          <div v-else-if="debateResult" class="debate-result">
            <div class="result-header">
              <div class="risk-badge" :class="riskLevel">
                <span class="risk-label">风险等级</span>
                <span class="risk-value">{{ riskLevelText }}</span>
              </div>
              <el-tag size="large" type="info">
                置信度 {{ debateResult.confidence }}%
              </el-tag>
            </div>

            <div class="debate-agents">
              <div class="agent-opinion finance">
                <div class="agent-header">
                  <span class="agent-icon">📊</span>
                  <span class="agent-name">财务分析体</span>
                </div>
                <div class="agent-content" v-html="renderMarkdown(debateResult.bull_analysis)"></div>
              </div>

              <div class="agent-opinion risk">
                <div class="agent-header">
                  <span class="agent-icon">🛡️</span>
                  <span class="agent-name">风险评估体</span>
                </div>
                <div class="agent-content" v-html="renderMarkdown(debateResult.bear_analysis)"></div>
              </div>
            </div>

            <div class="consensus-section">
              <div class="consensus-header">
                <el-icon><Tickets /></el-icon>
                <span>🎯 综合判决</span>
              </div>
              <div class="consensus-content" v-html="renderMarkdown(debateResult.judge_verdict)"></div>
            </div>
          </div>

          <div v-else class="empty-state">
            <div class="empty-visual">
              <span class="empty-icon">⚖️</span>
            </div>
            <p>选择公司开始多智能体风险审查</p>
          </div>
        </el-card>
      </div>

      <!-- 右侧面板 -->
      <div class="right-panel">
        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>📊 风险热力图</span>
            </div>
          </template>
          <div class="heatmap">
            <div class="heatmap-row" v-for="row in heatmapData" :key="row.label">
              <span class="heatmap-label">{{ row.label }}</span>
              <div class="heatmap-bar">
                <div 
                  class="heatmap-fill" 
                  :style="{ width: `${row.value}%`, background: row.color }"
                ></div>
              </div>
              <span class="heatmap-value">{{ row.value }}%</span>
            </div>
          </div>
        </el-card>

        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>📑 最近问询函</span>
            </div>
          </template>
          <div class="inquiry-list">
            <div v-for="item in recentInquiries" :key="item.id" class="inquiry-item">
              <div class="inquiry-icon">
                <el-icon><Document /></el-icon>
              </div>
              <div class="inquiry-info">
                <span class="inquiry-company">{{ item.company }}</span>
                <span class="inquiry-date">{{ item.date }}</span>
              </div>
              <el-tag :type="item.status === '已发送' ? 'success' : 'warning'" size="small">
                {{ item.status }}
              </el-tag>
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Document, Promotion, Tickets } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { agentQuery } from '../api'
import { useAuthStore } from '../stores/auth'

marked.setOptions({ breaks: true, gfm: true })

const renderMarkdown = (text) => {
  if (!text) return ''
  let cleaned = text.replace(/\*\*置信度\*\*[:：]\s*\d+%?/gi, '')
  cleaned = cleaned.replace(/\*\*参考来源\*\*[:：].*$/gim, '')
  cleaned = cleaned.replace(/^---+\s*$/gm, '')
  cleaned = cleaned.trim()
  return marked.parse(cleaned)
}

const authStore = useAuthStore()

const uploadUrl = '/api/parse-pdf'
const uploadHeaders = {
  Authorization: `Bearer ${authStore.token}`
}

const selectedCompany = ref('')
const uploadedFile = ref('')
const analyzing = ref(false)
const analyzingStatus = ref('')
const analyzeStep = ref(0)
const debateLoading = ref(false)
const debateAgentStep = ref(0)
const debateResult = ref(null)
const chatInput = ref('')
const chatMessages = ref([])
const chatContainer = ref(null)

const companies = ref([])

const riskStats = ref({ high: 3, medium: 8, low: 9 })

const highRiskCompanies = ref([
  { name: '高伟达软件', score: 85, reason: '研发效率异常', color: '#dc2626' },
  { name: '科蓝软件', score: 78, reason: '现金流与利润背离', color: '#ef4444' },
  { name: '润泽科技', score: 72, reason: '应收账款周转率下降', color: '#f87171' },
])

const heatmapData = ref([
  { label: '研发效率', value: 72, color: '#f59e0b' },
  { label: '现金流健康', value: 85, color: '#22c55e' },
  { label: '盈利质量', value: 65, color: '#f59e0b' },
  { label: '偿债能力', value: 90, color: '#22c55e' },
  { label: '成长性', value: 55, color: '#ef4444' },
])

const recentInquiries = ref([
  { id: 1, company: '高伟达软件', date: '2024-03-15', status: '已发送' },
  { id: 2, company: '科蓝软件', date: '2024-03-10', status: '待发送' },
  { id: 3, company: '广立微', date: '2024-03-05', status: '已发送' },
])

onMounted(async () => {
  try {
    const response = await fetch('/api/companies')
    const data = await response.json()
    companies.value = data.all_companies || []
  } catch (e) {
    companies.value = []
  }
})

const riskLevel = computed(() => {
  if (!debateResult.value) return 'safe'
  const score = debateResult.value.confidence || 70
  if (score >= 80) return 'high'
  if (score >= 60) return 'medium'
  return 'low'
})

const riskLevelText = computed(() => {
  if (riskLevel.value === 'high') return '高风险'
  if (riskLevel.value === 'medium') return '中风险'
  return '低风险'
})

const handleUploadSuccess = (response) => {
  uploadedFile.value = response.filename || '上传成功'
  ElMessage.success('PDF上传成功')
}

const handleUploadError = () => {
  ElMessage.error('上传失败')
}

const startRiskScan = async () => {
  if (!selectedCompany.value) {
    ElMessage.warning('请选择公司')
    return
  }
  chatInput.value = `${selectedCompany.value}是否存在财务风险？`
  await sendChat()
}

const selectRiskCompany = (company) => {
  selectedCompany.value = company.name
  startRiskScan()
}

const generateInquiryLetter = () => {
  if (!selectedCompany.value) {
    ElMessage.warning('请先选择公司')
    return
  }
  chatInput.value = `生成关于${selectedCompany.value}的问询函`
  sendChat()
}

const sendChat = async () => {
  if (!chatInput.value.trim() || analyzing.value) return
  
  const question = chatInput.value
  analyzing.value = true
  analyzingStatus.value = '多智能体分析中...'
  analyzeStep.value = 0
  debateLoading.value = true
  debateAgentStep.value = 0
  debateResult.value = null
  
  chatMessages.value.push({ role: 'user', content: `<strong>Q:</strong> ${question}` })
  chatInput.value = ''
  await nextTick()
  scrollChat()
  
  setTimeout(() => { analyzeStep.value = 1; analyzingStatus.value = '财务分析体启动...'; }, 500)
  setTimeout(() => { analyzeStep.value = 2; analyzingStatus.value = '风险评估体分析中...'; }, 2000)
  setTimeout(() => { analyzeStep.value = 3; analyzingStatus.value = '综合判决生成中...'; }, 4000)
  
  setTimeout(() => { debateAgentStep.value = 1 }, 600)
  setTimeout(() => { debateAgentStep.value = 2 }, 2500)
  setTimeout(() => { debateAgentStep.value = 3 }, 5000)
  
  try {
    const response = await agentQuery({
      question,
      user_type: 'regulator',
      company: selectedCompany.value
    })
    
    debateResult.value = response.data
    chatMessages.value.push({ role: 'assistant', content: response.data.answer })
    
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '分析失败')
    chatMessages.value.push({ role: 'assistant', content: '分析失败，请重试。' })
  } finally {
    analyzing.value = false
    analyzeStep.value = 0
    debateLoading.value = false
    debateAgentStep.value = 0
    await nextTick()
    scrollChat()
  }
}

const scrollChat = () => {
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}
</script>

<style scoped>
.regulator-container {
  max-width: 1600px;
  margin: 0 auto;
}

.welcome-banner {
  background: linear-gradient(135deg, #1e3a5f 0%, #0d2137 100%);
  border-radius: 16px;
  padding: 24px 32px;
  margin-bottom: 24px;
  color: white;
  display: flex;
  justify-content: space-between;
  align-items: center;
  border: 1px solid #2d5a87;
}

.banner-content h1 {
  font-size: 24px;
  margin: 0 0 4px 0;
}

.banner-content p {
  margin: 0;
  opacity: 0.9;
  font-size: 13px;
}

.banner-stats {
  display: flex;
  gap: 24px;
}

.stat-item {
  text-align: center;
  padding: 10px 16px;
  background: rgba(255,255,255,0.1);
  border-radius: 8px;
  border-left: 3px solid;
}

.stat-item .stat-value {
  display: block;
  font-size: 24px;
  font-weight: 700;
}

.stat-item .stat-value.danger { border-color: #dc2626; color: #fca5a5; }
.stat-item .stat-value.warning { border-color: #f59e0b; color: #fcd34d; }
.stat-item .stat-value.success { border-color: #22c55e; color: #86efac; }

.stat-item .stat-label {
  font-size: 11px;
  opacity: 0.8;
}

.main-content {
  display: grid;
  grid-template-columns: 280px 1fr 260px;
  gap: 20px;
}

.panel-card {
  border-radius: 12px;
  background: #fff;
}

.card-header {
  font-weight: 600;
  font-size: 14px;
}

.upload-icon {
  font-size: 36px;
  color: #1e3a5f;
  margin-bottom: 8px;
}

.upload-text span {
  font-size: 13px;
  color: #666;
}

.uploaded-file {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 10px;
  background: #f0f4f8;
  border-radius: 8px;
  color: #1e3a5f;
  font-size: 13px;
}

.company-select {
  width: 100%;
  margin-bottom: 12px;
}

.scan-btn {
  width: 100%;
  background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%);
  border: none;
}

.risk-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.risk-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: #fef2f2;
  border-radius: 8px;
  cursor: pointer;
  border-left: 3px solid #dc2626;
}

.risk-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.risk-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.risk-name {
  font-weight: 600;
  font-size: 13px;
}

.risk-reason {
  font-size: 11px;
  color: #666;
}

.risk-score {
  font-weight: 700;
  color: #dc2626;
}

.inquiry-btn {
  width: 100%;
  background: linear-gradient(135deg, #1e3a5f 0%, #0d2137 100%);
  border: none;
}

/* 智能问答 */
.chat-card {
  margin-bottom: 20px;
}

.chat-messages {
  max-height: 300px;
  overflow-y: auto;
  margin-bottom: 12px;
  padding: 4px;
}

.chat-message {
  margin-bottom: 10px;
  padding: 10px 14px;
  border-radius: 10px;
  font-size: 13px;
  line-height: 1.5;
}

.chat-message.user {
  background: #1e3a5f;
  color: white;
  margin-left: 30px;
}

.chat-message.assistant {
  background: #f5f5f5;
  color: #333;
  margin-right: 30px;
}

.chat-message.analyzing {
  background: #f5f5f5;
}

.analyzing-content { padding: 10px; }
.thinking-dots { display: flex; gap: 6px; margin-bottom: 12px; }
.thinking-dots span { width: 8px; height: 8px; background: #1e3a5f; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out; }
.thinking-dots span:nth-child(1) { animation-delay: -0.32s; }
.thinking-dots span:nth-child(2) { animation-delay: -0.16s; }
@keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }

.thinking-steps { display: flex; flex-direction: column; gap: 6px; margin-bottom: 10px; }
.step { display: flex; align-items: center; gap: 8px; font-size: 13px; color: #999; padding: 6px 10px; background: #f5f5f5; border-radius: 6px; }
.step.active { color: #1e3a5f; background: #eff6ff; font-weight: 500; }
.step-icon { font-size: 14px; }
.thinking-status { font-size: 12px; color: #666; }

.message-content {
  word-break: break-word;
}

.chat-input {
  display: flex;
  gap: 10px;
}

.chat-input .el-input {
  flex: 1;
}

.chat-input :deep(.el-input__wrapper) {
  padding-right: 4px;
}

.chat-input :deep(.el-button) {
  background: #d1d5db;
  border: none;
  color: white;
  transition: all 0.2s;
}

.chat-input :deep(.el-button.send-btn-active) {
  background: linear-gradient(135deg, #1e3a5f 0%, #0d2137 100%);
}

.chat-input :deep(.el-button:disabled) {
  background: #d1d5db;
}

/* 辩论室 */
.debate-card {
  border-top: 3px solid #1e3a5f;
}

.debate-loading { padding: 10px 0; }
.debate-loading-header { font-size: 14px; font-weight: 600; color: #1e3a5f; margin-bottom: 16px; text-align: center; }
.debate-agents-loading { display: flex; flex-direction: column; gap: 10px; }
.agent-loading { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 10px; background: #f5f5f5; opacity: 0.6; transition: all 0.3s; }
.agent-loading.active { opacity: 1; background: #fff; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.agent-loading.bull.active { border-left: 3px solid #3b82f6; }
.agent-loading.bear.active { border-left: 3px solid #dc2626; }
.agent-loading.judge.active { border-left: 3px solid #f59e0b; }
.agent-loading-icon { font-size: 20px; }
.agent-loading-info { flex: 1; display: flex; flex-direction: column; }
.agent-loading-name { font-size: 13px; font-weight: 600; }
.agent-loading-status { font-size: 12px; color: #999; }
.agent-loading.active .agent-loading-status { color: #666; }
.agent-loading-progress { width: 100px; height: 4px; background: #e5e7eb; border-radius: 2px; overflow: hidden; }
.agent-loading-progress .progress-bar { height: 100%; background: linear-gradient(90deg, #1e3a5f 0%, #3b82f6 100%); border-radius: 2px; animation: progress 1.5s ease-in-out infinite; }
@keyframes progress { 0% { width: 0%; } 100% { width: 100%; } }
.agent-loading-check { width: 24px; height: 24px; background: #22c55e; color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; }
.agent-loading.judge .agent-loading-progress .progress-bar { background: linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%); }
.agent-loading.judge .agent-loading-check { background: #f59e0b; }
.agent-loading.bear .agent-loading-progress .progress-bar { background: linear-gradient(90deg, #dc2626 0%, #f87171 100%); }

.debate-result {
  padding: 8px 0;
}

.result-header {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  align-items: center;
}

.risk-badge {
  padding: 10px 16px;
  border-radius: 10px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.risk-badge.high { background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%); color: white; }
.risk-badge.medium { background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); color: white; }
.risk-badge.low { background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%); color: white; }

.risk-label {
  font-size: 10px;
  opacity: 0.9;
}

.risk-value {
  font-size: 18px;
  font-weight: 700;
}

.debate-agents {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 16px;
}

.agent-opinion {
  padding: 12px;
  border-radius: 10px;
}

.agent-opinion.finance {
  background: linear-gradient(135deg, #eff6ff 0%, #dbeafe 100%);
  border-left: 3px solid #3b82f6;
}

.agent-opinion.risk {
  background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
  border-left: 3px solid #dc2626;
}

.agent-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.agent-icon {
  font-size: 16px;
}

.agent-name {
  font-weight: 600;
  font-size: 13px;
}

.agent-content {
  color: #555;
  font-size: 13px;
  line-height: 1.5;
}

.consensus-section {
  background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
  padding: 12px;
  border-radius: 10px;
  border-left: 3px solid #f59e0b;
}

.consensus-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
  font-weight: 600;
  font-size: 13px;
  color: #92400e;
}

.consensus-content {
  color: #78350f;
  font-size: 13px;
  line-height: 1.5;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 20px;
  color: #999;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 12px;
}

/* 风险热力图 */
.heatmap {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.heatmap-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.heatmap-label {
  width: 65px;
  font-size: 12px;
  color: #666;
}

.heatmap-bar {
  flex: 1;
  height: 10px;
  background: #e5e7eb;
  border-radius: 5px;
  overflow: hidden;
}

.heatmap-fill {
  height: 100%;
  border-radius: 5px;
}

.heatmap-value {
  width: 35px;
  text-align: right;
  font-size: 11px;
  font-weight: 600;
}

/* 问询函列表 */
.inquiry-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.inquiry-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: #f9fafb;
  border-radius: 8px;
}

.inquiry-icon {
  width: 32px;
  height: 32px;
  background: #fee2e2;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #dc2626;
}

.inquiry-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.inquiry-company {
  font-weight: 500;
  font-size: 13px;
}

.inquiry-date {
  font-size: 11px;
  color: #999;
}
</style>
