<template>
  <div class="investor-container">
    <div class="welcome-banner">
      <div class="banner-content">
        <h1>投资者工作台</h1>
        <p>多智能体辩论 · 智能投资决策支持</p>
      </div>
    </div>

    <div class="main-content">
      <!-- 左侧面板 -->
      <div class="left-panel">
        <el-card class="panel-card">
          <template #header>
            <div class="card-header">上传财报PDF</div>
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
            <div class="upload-text">拖拽PDF到此处</div>
          </el-upload>
          <div v-if="uploadedFile" class="uploaded-file">
            <el-icon><Document /></el-icon>
            <span>{{ uploadedFile }}</span>
          </div>
        </el-card>

        <el-card class="panel-card">
          <template #header>
            <div class="card-header">板块选择</div>
          </template>
          <el-radio-group v-model="selectedSector" size="default" @change="onSectorChange">
            <el-radio-button label="全部" value="全部" />
            <el-radio-button label="信息技术" value="信息技术" />
            <el-radio-button label="水电煤气" value="水电煤气" />
            <el-radio-button label="农林牧渔" value="农林牧渔" />
            <el-radio-button label="金融业" value="金融业" />
          </el-radio-group>
        </el-card>

        <el-card class="panel-card ranking-card">
          <template #header>
            <div class="card-header">
              <span>🏆 板块排名</span>
              <span class="company-count">{{ displayedCompanies.length }}家</span>
            </div>
          </template>
          <div class="ranking-list">
            <div
              v-for="(company, index) in displayedCompanies"
              :key="company"
              class="ranking-item"
              :class="{ selected: selectedCompany === company }"
              @click="selectCompany(company)"
            >
              <div class="rank-badge" :class="`rank-${Math.min(index + 1, 3)}`">{{ index + 1 }}</div>
              <div class="company-info">
                <span class="company-name">{{ company }}</span>
              </div>
            </div>
          </div>
        </el-card>
      </div>

      <!-- 中央面板 -->
      <div class="center-panel">
        <!-- 智能问答 -->
        <el-card class="panel-card chat-card">
          <template #header>
            <div class="card-header">智能问答</div>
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
              placeholder="问：高伟达值得投资吗？"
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
          <div class="hot-questions">
            <span class="hot-label">热门问答：</span>
            <el-tag 
              v-for="q in hotQuestions" 
              :key="q"
              @click="askHotQuestion(q)"
              class="hot-tag"
            >
              {{ q }}
            </el-tag>
          </div>
        </el-card>

        <!-- 辩论室 -->
        <el-card class="panel-card debate-card">
          <template #header>
            <div class="card-header">
              <span>投资价值辩论室</span>
              <el-tag v-if="selectedCompany" type="danger">{{ selectedCompany }}</el-tag>
            </div>
          </template>
          
          <div v-if="debateLoading" class="debate-loading">
            <div class="debate-loading-header">多智能体辩论中...</div>
            <div class="debate-agents-loading">
              <div class="agent-loading bull" :class="{ active: debateAgentStep >= 1 }">
                <div class="agent-loading-icon">📈</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">看多分析师</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 1 ? '分析完成' : '正在分析利好因素...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 1">
                  <div class="progress-bar"></div>
                </div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>

              <div class="agent-loading bear" :class="{ active: debateAgentStep >= 2 }">
                <div class="agent-loading-icon">📉</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">看空分析师</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 2 ? '分析完成' : '正在分析风险因素...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 2">
                  <div class="progress-bar"></div>
                </div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>

              <div class="agent-loading judge" :class="{ active: debateAgentStep >= 3 }">
                <div class="agent-loading-icon">⚖️</div>
                <div class="agent-loading-info">
                  <span class="agent-loading-name">裁判</span>
                  <span class="agent-loading-status">{{ debateAgentStep >= 3 ? '判决完成' : '正在综合评估...' }}</span>
                </div>
                <div class="agent-loading-progress" v-if="debateAgentStep < 3">
                  <div class="progress-bar"></div>
                </div>
                <div class="agent-loading-check" v-else>✓</div>
              </div>
            </div>
          </div>

          <div v-else-if="debateResult" class="debate-result">
            <div class="result-header">
              <div class="score-badge">
                <span class="score-value">{{ debateResult.confidence || 70 }}</span>
                <span class="score-label">综合评分</span>
              </div>
              <el-tag type="danger" size="large">{{ investmentAdvice }}</el-tag>
            </div>

            <div class="debate-agents">
              <div class="agent-opinion bull">
                <div class="agent-header">
                  <span class="agent-icon">📈</span>
                  <span class="agent-name">看多观点</span>
                </div>
                <div class="agent-content" v-html="renderMarkdown(debateResult.bull_analysis)"></div>
              </div>

              <div class="agent-opinion bear">
                <div class="agent-header">
                  <span class="agent-icon">📉</span>
                  <span class="agent-name">看空观点</span>
                </div>
                <div class="agent-content" v-html="renderMarkdown(debateResult.bear_analysis)"></div>
              </div>
            </div>

            <div class="judge-verdict">
              <div class="verdict-header">⚖️ 裁判结论</div>
              <div class="verdict-content" v-html="renderMarkdown(debateResult.judge_verdict)"></div>
            </div>
          </div>

          <div v-else class="empty-state">
            <div class="empty-icon">💹</div>
            <p>选择公司或输入问题开始投资分析</p>
          </div>
        </el-card>
      </div>

      <!-- 右侧面板 -->
      <div class="right-panel">
        <el-card class="panel-card">
          <template #header>
            <div class="card-header">公司搜索</div>
          </template>
          <el-select
            v-model="searchCompany"
            filterable
            placeholder="搜索公司..."
            size="large"
            class="company-search"
            @change="selectCompanyBySearch"
          >
            <el-option
              v-for="company in allCompanies"
              :key="company"
              :label="company"
              :value="company"
            />
          </el-select>
        </el-card>

        <el-card class="panel-card">
          <template #header>
            <div class="card-header">对比分析</div>
          </template>
          <el-select v-model="compareA" filterable placeholder="选择公司A..." class="compare-select">
            <el-option v-for="c in allCompanies" :key="c" :label="c" :value="c" />
          </el-select>
          <div class="vs-divider">VS</div>
          <el-select v-model="compareB" filterable placeholder="选择公司B..." class="compare-select">
            <el-option v-for="c in allCompanies" :key="c" :label="c" :value="c" />
          </el-select>
          <el-button type="danger" @click="compareTwoCompanies" :loading="analyzing" class="compare-btn">
            开始对比
          </el-button>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, h, markRaw } from 'vue'
import { ElMessage } from 'element-plus'
import { UploadFilled, Document, Promotion } from '@element-plus/icons-vue'
import { marked } from 'marked'
import { agentQuery } from '../api'
import { useAuthStore } from '../stores/auth'

// 配置 marked
marked.setOptions({
  breaks: true,
  gfm: true
})

// 渲染 markdown 为 HTML，并清理元数据标签
const renderMarkdown = (text) => {
  if (!text) return ''
  // 清理元数据行（如 **置信度**: 60%）
  let cleaned = text.replace(/\*\*置信度\*\*[:：]\s*\d+%?/gi, '')
  cleaned = cleaned.replace(/\*\*参考来源\*\*[:：].*$/gim, '')
  cleaned = cleaned.replace(/^---+\s*$/gm, '')
  cleaned = cleaned.replace(/^[\*#]+$/gm, '')
  cleaned = cleaned.trim()
  return marked.parse(cleaned)
}

// 渲染纯文本（不带 markdown 格式）
const renderText = (text) => {
  if (!text) return ''
  let cleaned = text.replace(/\*\*置信度\*\*[:：]\s*\d+%?/gi, '')
  cleaned = cleaned.replace(/\*\*参考来源\*\*[:：].*$/gim, '')
  cleaned = cleaned.replace(/^---+\s*$/gm, '')
  cleaned = cleaned.replace(/^[\*#]+$/gm, '')
  cleaned = cleaned.trim()
  return cleaned
}

const authStore = useAuthStore()

const uploadUrl = '/api/parse-pdf'
const uploadHeaders = { Authorization: `Bearer ${authStore.token}` }

const selectedSector = ref('全部')
const selectedCompany = ref('')
const searchCompany = ref('')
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
const compareA = ref('')
const compareB = ref('')

const allCompanies = ref([])
const sectorsMap = ref({})
const displayedCompanies = ref([])

const hotQuestions = [
  '高伟达值得投资吗？',
  '哪家公司的盈利能力最强？',
  '信息技术板块趋势如何？',
  '金融业哪个最有投资价值？'
]

const investmentAdvice = computed(() => {
  if (!debateResult.value) return ''
  const score = debateResult.value.confidence || 70
  if (score >= 80) return '强烈推荐'
  if (score >= 70) return '建议持有'
  if (score >= 60) return '谨慎投资'
  return '暂不推荐'
})

onMounted(async () => {
  await loadCompanies()
})

const loadCompanies = async () => {
  try {
    const response = await fetch('/api/companies')
    const data = await response.json()
    allCompanies.value = data.all_companies || []
    sectorsMap.value = data.sectors_map || {}
    updateDisplayedCompanies()
  } catch (e) {
    allCompanies.value = []
  }
}

const updateDisplayedCompanies = () => {
  if (selectedSector.value === '全部') {
    displayedCompanies.value = [...allCompanies.value]
  } else {
    displayedCompanies.value = sectorsMap.value[selectedSector.value] || []
  }
}

const onSectorChange = () => {
  updateDisplayedCompanies()
}

const handleUploadSuccess = (response) => {
  uploadedFile.value = response.filename || '上传成功'
  ElMessage.success('PDF上传成功')
}

const handleUploadError = () => {
  ElMessage.error('上传失败')
}

const selectCompany = (company) => {
  selectedCompany.value = company
  chatInput.value = `${company}的投资价值如何？`
  sendChat()
}

const selectCompanyBySearch = (company) => {
  selectedCompany.value = company
  chatInput.value = `${company}的投资价值如何？`
  sendChat()
}

const askHotQuestion = (question) => {
  chatInput.value = question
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
  
  // 聊天区动画步骤
  setTimeout(() => { analyzeStep.value = 1; analyzingStatus.value = '财务分析体启动...'; }, 500)
  setTimeout(() => { analyzeStep.value = 2; analyzingStatus.value = '风险评估体分析中...'; }, 2000)
  setTimeout(() => { analyzeStep.value = 3; analyzingStatus.value = '综合判决生成中...'; }, 4000)
  
  // 辩论室动画步骤
  setTimeout(() => { debateAgentStep.value = 1 }, 600)
  setTimeout(() => { debateAgentStep.value = 2 }, 2500)
  setTimeout(() => { debateAgentStep.value = 3 }, 5000)
  
  try {
    const response = await agentQuery({
      question,
      user_type: 'investor',
      company: selectedCompany.value
    })
    
    debateResult.value = response.data
    chatMessages.value.push({ role: 'assistant', content: response.data.answer })
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '分析失败')
    chatMessages.value.push({ role: 'assistant', content: '抱歉，分析失败请重试。' })
  } finally {
    analyzing.value = false
    analyzeStep.value = 0
    debateLoading.value = false
    debateAgentStep.value = 0
    await nextTick()
    scrollChat()
  }
}

const compareTwoCompanies = async () => {
  if (!compareA.value || !compareB.value) {
    ElMessage.warning('请选择两家公司')
    return
  }
  chatInput.value = `${compareA.value}和${compareB.value}哪个更值得投资？`
  await sendChat()
}

const scrollChat = () => {
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}
</script>

<style scoped>
.investor-container { max-width: 1600px; margin: 0 auto; }

.welcome-banner {
  background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%);
  border-radius: 16px;
  padding: 24px 32px;
  margin-bottom: 24px;
  color: white;
}
.banner-content h1 { font-size: 26px; margin: 0 0 6px 0; font-weight: 600; }
.banner-content p { margin: 0; opacity: 0.9; font-size: 14px; }

.main-content { display: grid; grid-template-columns: 280px 1fr 260px; gap: 20px; }

.panel-card { border-radius: 12px; }
.card-header { font-weight: 600; font-size: 14px; display: flex; justify-content: space-between; align-items: center; }
.company-count { font-size: 12px; color: #999; font-weight: normal; }

.upload-icon { font-size: 40px; color: #dc2626; margin-bottom: 8px; }
.upload-text { font-size: 13px; color: #666; }
.uploaded-file { display: flex; align-items: center; gap: 8px; margin-top: 12px; padding: 10px; background: #fef2f2; border-radius: 8px; color: #dc2626; font-size: 13px; }

.el-radio-group { display: flex; flex-direction: column; gap: 8px; }
.ranking-list { display: flex; flex-direction: column; gap: 8px; max-height: 300px; overflow-y: auto; }
.ranking-item { display: flex; align-items: center; gap: 10px; padding: 10px; background: #fafafa; border-radius: 8px; cursor: pointer; transition: all 0.2s; }
.ranking-item:hover { background: #f0f0f0; }
.ranking-item.selected { background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%); border: 1px solid #dc2626; }
.rank-badge { width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 12px; color: white; }
.rank-1 { background: linear-gradient(135deg, #fbbf24 0%, #f59e0b 100%); }
.rank-2 { background: linear-gradient(135deg, #9ca3af 0%, #6b7280 100%); }
.rank-3 { background: linear-gradient(135deg, #d97706 0%, #b45309 100%); }
.company-info { flex: 1; }
.company-name { font-size: 13px; font-weight: 500; }

.chat-card { margin-bottom: 20px; }
.chat-messages { max-height: 280px; overflow-y: auto; margin-bottom: 12px; }
.chat-message { margin-bottom: 10px; padding: 12px 14px; border-radius: 12px; font-size: 14px; line-height: 1.6; }
.chat-message.user { background: #dc2626; color: white; margin-left: 40px; }
.chat-message.assistant { background: #f5f5f5; color: #333; margin-right: 40px; }
.message-content { word-break: break-word; }

.analyzing-content { padding: 10px; }
.thinking-dots { display: flex; gap: 6px; margin-bottom: 12px; }
.thinking-dots span { width: 8px; height: 8px; background: #dc2626; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out; }
.thinking-dots span:nth-child(1) { animation-delay: -0.32s; }
.thinking-dots span:nth-child(2) { animation-delay: -0.16s; }
@keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }

.thinking-steps { display: flex; flex-direction: column; gap: 6px; margin-bottom: 10px; }
.step { display: flex; align-items: center; gap: 8px; font-size: 13px; color: #999; padding: 6px 10px; background: #f5f5f5; border-radius: 6px; }
.step.active { color: #dc2626; background: #fef2f2; font-weight: 500; }
.step-icon { font-size: 14px; }
.thinking-status { font-size: 12px; color: #666; }

.chat-input { display: flex; gap: 10px; }
.chat-input .el-input { flex: 1; }
.chat-input :deep(.el-button) { background: #d1d5db; border: none; color: white; transition: all 0.2s; }
.chat-input :deep(.el-button.send-btn-active) { background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); }
.chat-input :deep(.el-button:disabled) { background: #d1d5db; }

.hot-questions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; align-items: center; }
.hot-label { font-size: 12px; color: #999; }
.hot-tag { cursor: pointer; font-size: 12px; }

.debate-card { border-top: 3px solid #dc2626; }

.debate-loading { padding: 10px 0; }
.debate-loading-header { font-size: 14px; font-weight: 600; color: #dc2626; margin-bottom: 16px; text-align: center; }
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
.agent-loading-progress .progress-bar { height: 100%; background: linear-gradient(90deg, #dc2626 0%, #f87171 100%); border-radius: 2px; animation: progress 1.5s ease-in-out infinite; }
@keyframes progress { 0% { width: 0%; } 100% { width: 100%; } }
.agent-loading-check { width: 24px; height: 24px; background: #22c55e; color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; }
.agent-loading.judge .agent-loading-progress .progress-bar { background: linear-gradient(90deg, #f59e0b 0%, #fbbf24 100%); }
.agent-loading.judge .agent-loading-check { background: #f59e0b; }
.agent-loading.bear .agent-loading-progress .progress-bar { background: linear-gradient(90deg, #dc2626 0%, #f87171 100%); }
.debate-result { padding: 8px 0; }
.result-header { display: flex; gap: 16px; margin-bottom: 16px; align-items: center; }
.score-badge { padding: 12px 20px; background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); border-radius: 12px; color: white; text-align: center; }
.score-value { display: block; font-size: 28px; font-weight: 700; }
.score-label { font-size: 11px; opacity: 0.9; }

.debate-agents { display: flex; flex-direction: column; gap: 12px; margin-bottom: 16px; }
.agent-opinion { padding: 14px; border-radius: 12px; }
.agent-opinion.bull { background: linear-gradient(135deg, #f0fdf4 0%, #dcfce7 100%); border-left: 4px solid #22c55e; }
.agent-opinion.bear { background: linear-gradient(135deg, #fef2f2 0%, #fee2e2 100%); border-left: 4px solid #dc2626; }
.agent-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.agent-icon { font-size: 18px; }
.agent-name { font-weight: 600; font-size: 14px; }
.agent-content { color: #555; font-size: 13px; line-height: 1.6; }

.judge-verdict { background: linear-gradient(135deg, #fef3c7 0%, #fde68a 100%); padding: 14px; border-radius: 12px; border-left: 4px solid #f59e0b; }
.verdict-header { font-weight: 600; font-size: 14px; color: #92400e; margin-bottom: 8px; }
.verdict-content { color: #78350f; font-size: 13px; line-height: 1.6; }

.empty-state { display: flex; flex-direction: column; align-items: center; padding: 50px 20px; color: #999; }
.empty-icon { font-size: 56px; margin-bottom: 12px; }

.company-search { width: 100%; }

/* Markdown 渲染样式 */
.agent-content :deep(h1),
.agent-content :deep(h2),
.agent-content :deep(h3),
.verdict-content :deep(h1),
.verdict-content :deep(h2),
.verdict-content :deep(h3) {
  font-size: 14px;
  font-weight: 600;
  margin: 4px 0;
  color: inherit;
}

.agent-content :deep(p),
.verdict-content :deep(p) {
  margin: 4px 0;
}

.agent-content :deep(ul),
.agent-content :deep(ol),
.verdict-content :deep(ul),
.verdict-content :deep(ol) {
  margin: 4px 0;
  padding-left: 20px;
}

.agent-content :deep(li),
.verdict-content :deep(li) {
  margin: 2px 0;
  list-style: decimal;
}

.agent-content :deep(strong),
.verdict-content :deep(strong) {
  font-weight: 600;
  color: #dc2626;
}

.agent-content :deep(em),
.verdict-content :deep(em) {
  font-style: italic;
}

.agent-content :deep(code),
.verdict-content :deep(code) {
  background: #f3f4f6;
  padding: 1px 4px;
  border-radius: 3px;
  font-size: 12px;
}

.agent-content :deep(hr),
.verdict-content :deep(hr) {
  border: none;
  border-top: 1px dashed #ddd;
  margin: 8px 0;
}

.compare-select { width: 100%; margin-bottom: 6px; }
.vs-divider { text-align: center; font-weight: 700; color: #999; font-size: 12px; margin: 4px 0; }
.compare-btn { width: 100%; margin-top: 8px; background: linear-gradient(135deg, #dc2626 0%, #991b1b 100%); border: none; }
</style>
