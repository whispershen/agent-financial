<template>
  <div class="executive-container">
    <div class="welcome-banner">
      <div class="banner-content">
        <h1>🏢 企业高管工作台</h1>
        <p>基于多智能体辩论的智能财务分析系统</p>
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
              <span>🔍 快捷诊断</span>
            </div>
          </template>
          <div class="quick-actions">
            <el-button @click="quickDiagnose('研发效率诊断', '分析我的研发效率如何？')">
              研发效率诊断
            </el-button>
            <el-button @click="quickDiagnose('竞品对标分析', '和用友网络对比，我的差距在哪里？')">
              竞品对标分析
            </el-button>
            <el-button @click="quickDiagnose('人效分析', '分析我的人效表现')">
              人效分析
            </el-button>
            <el-button @click="quickDiagnose('现金流评估', '我的现金流状况如何？')">
              现金流评估
            </el-button>
          </div>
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
                    <span class="step-icon">🔍</span> 研发诊断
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
              placeholder="问：我的研发投入产出比如何？"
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
              <span>🤖 智能体辩论分析</span>
            </div>
          </template>
          
          <div v-if="debateLoading" class="debate-loading">
            <div class="debate-loading-header">多智能体辩论中...</div>
            <div class="debate-agents-loading">
              <div class="agent-loading bull" :class="{ active: debateAgentStep >= 1 }">
                <div class="agent-loading-icon">📈</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">多头分析师</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 1 ? '分析完成' : '正在分析利好因素...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 1"><div class="progress-bar"></div></div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>
              <div class="agent-loading bear" :class="{ active: debateAgentStep >= 2 }">
                <div class="agent-loading-icon">📉</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">空头分析师</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 2 ? '分析完成' : '正在分析风险因素...' }}</span>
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
              <el-tag type="success">置信度 {{ debateResult.confidence }}%</el-tag>
              <el-tag type="info">{{ debateResult.intent_type }}</el-tag>
            </div>

            <div class="debate-agents">
              <div class="agent-opinion bull">
                <div class="agent-header">
                  <span class="agent-emoji">📈</span>
                  <span class="agent-name">多头观点</span>
                </div>
                <div class="agent-content" v-html="renderMarkdown(debateResult.bull_analysis)"></div>
              </div>

              <div class="agent-opinion bear">
                <div class="agent-header">
                  <span class="agent-emoji">📉</span>
                  <span class="agent-name">空头观点</span>
                </div>
                <div class="agent-content" v-html="renderMarkdown(debateResult.bear_analysis)"></div>
              </div>
            </div>

            <div class="judge-verdict">
              <div class="verdict-header">
                <el-icon><Tickets /></el-icon>
                <span>⚖️ 裁判结论</span>
              </div>
              <div class="verdict-content" v-html="renderMarkdown(debateResult.judge_verdict)"></div>
            </div>
          </div>

          <div v-else class="empty-state">
            <div class="empty-visual">
              <span class="empty-icon">🤖</span>
            </div>
            <p>输入问题或选择快捷诊断开始分析</p>
          </div>
        </el-card>
      </div>

      <!-- 右侧面板 -->
      <div class="right-panel">
        <el-card class="panel-card">
          <template #header>
            <div class="card-header">
              <span>📊 可比公司</span>
            </div>
          </template>
          <div class="company-list">
            <div 
              v-for="company in companies.slice(0, 10)" 
              :key="company"
              class="company-item"
              @click="selectCompany(company)"
            >
              {{ company }}
            </div>
          </div>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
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

const companies = ref([])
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

onMounted(async () => {
  try {
    const response = await fetch('/api/companies')
    const data = await response.json()
    companies.value = data.all_companies || []
  } catch (e) {
    companies.value = []
  }
})

const handleUploadSuccess = (response) => {
  uploadedFile.value = response.filename || '上传成功'
  ElMessage.success('PDF上传成功，正在解析...')
}

const handleUploadError = () => {
  ElMessage.error('上传失败')
}

const quickDiagnose = (title, question) => {
  chatInput.value = question
  sendChat()
}

const selectCompany = (company) => {
  chatInput.value = `和${company}对比，我的优势和劣势在哪里？`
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
  setTimeout(() => { analyzeStep.value = 2; analyzingStatus.value = '研发诊断体分析中...'; }, 2000)
  setTimeout(() => { analyzeStep.value = 3; analyzingStatus.value = '综合判决生成中...'; }, 4000)
  
  setTimeout(() => { debateAgentStep.value = 1 }, 600)
  setTimeout(() => { debateAgentStep.value = 2 }, 2500)
  setTimeout(() => { debateAgentStep.value = 3 }, 5000)
  
  try {
    const response = await agentQuery({
      question,
      user_type: 'executive',
      company: ''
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
.executive-container {
  max-width: 1600px;
  margin: 0 auto;
}

.welcome-banner {
  background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
  border-radius: 16px;
  padding: 24px 32px;
  margin-bottom: 24px;
  color: white;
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

.main-content {
  display: grid;
  grid-template-columns: 280px 1fr 240px;
  gap: 20px;
}

.panel-card {
  border-radius: 12px;
}

.card-header {
  font-weight: 600;
  font-size: 14px;
}

.upload-icon {
  font-size: 36px;
  color: #3b82f6;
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
  background: #eff6ff;
  border-radius: 8px;
  color: #3b82f6;
  font-size: 13px;
}

.quick-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.quick-actions .el-button {
  justify-content: flex-start;
  text-align: left;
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
  background: #3b82f6;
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
.thinking-dots span { width: 8px; height: 8px; background: #3b82f6; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out; }
.thinking-dots span:nth-child(1) { animation-delay: -0.32s; }
.thinking-dots span:nth-child(2) { animation-delay: -0.16s; }
@keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }

.thinking-steps { display: flex; flex-direction: column; gap: 6px; margin-bottom: 10px; }
.step { display: flex; align-items: center; gap: 8px; font-size: 13px; color: #999; padding: 6px 10px; background: #f5f5f5; border-radius: 6px; }
.step.active { color: #3b82f6; background: #eff6ff; font-weight: 500; }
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
  background: linear-gradient(135deg, #3b82f6 0%, #1d4ed8 100%);
}

.chat-input :deep(.el-button:disabled) {
  background: #d1d5db;
}

/* 辩论室 */
.debate-card {
  border-top: 3px solid #3b82f6;
}

.debate-loading { padding: 10px 0; }
.debate-loading-header { font-size: 14px; font-weight: 600; color: #3b82f6; margin-bottom: 16px; text-align: center; }
.debate-agents-loading { display: flex; flex-direction: column; gap: 10px; }
.agent-loading { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 10px; background: #f5f5f5; opacity: 0.6; transition: all 0.3s; }
.agent-loading.active { opacity: 1; background: #fff; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.agent-loading.bull.active { border-left: 3px solid #22c55e; }
.agent-loading.bear.active { border-left: 3px solid #dc2626; }
.agent-loading.judge.active { border-left: 3px solid #f59e0b; }
.agent-loading-icon { font-size: 20px; }
.agent-loading-info { flex: 1; display: flex; flex-direction: column; }
.agent-loading-name { font-size: 13px; font-weight: 600; }
.agent-loading-status { font-size: 12px; color: #999; }
.agent-loading.active .agent-loading-status { color: #666; }
.agent-loading-progress { width: 100px; height: 4px; background: #e5e7eb; border-radius: 2px; overflow: hidden; }
.agent-loading-progress .progress-bar { height: 100%; background: linear-gradient(90deg, #3b82f6 0%, #60a5fa 100%); border-radius: 2px; animation: progress 1.5s ease-in-out infinite; }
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
  gap: 10px;
  margin-bottom: 16px;
}

.debate-agents {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 16px;
}

.agent-opinion {
  padding: 12px;
  border-radius: 10px;
}

.agent-opinion.bull {
  background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%);
  border-left: 3px solid #22c55e;
}

.agent-opinion.bear {
  background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%);
  border-left: 3px solid #dc2626;
}

.agent-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.agent-emoji {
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

.judge-verdict {
  background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%);
  padding: 12px;
  border-radius: 10px;
  border-left: 3px solid #f59e0b;
}

.verdict-header {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 6px;
  font-weight: 600;
  font-size: 13px;
  color: #92400e;
}

.verdict-content {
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

.company-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.company-item {
  padding: 8px 10px;
  background: #f9fafb;
  border-radius: 6px;
  font-size: 12px;
  cursor: pointer;
  transition: all 0.2s;
}

.company-item:hover {
  background: #eff6ff;
  color: #3b82f6;
}
</style>
