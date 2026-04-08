<template>
  <div class="agent-chat-container">
    <!-- 左侧边栏 -->
    <aside class="sidebar">
      <div class="sidebar-header">
        <el-icon size="32" color="#E53935"><ChatDotRound /></el-icon>
        <h3>智能分析助手</h3>
      </div>
      
      <div class="company-selector" v-if="userType === 'regulator'">
        <el-select v-model="selectedCompany" placeholder="选择公司" size="large" filterable>
          <el-option
            v-for="company in companies"
            :key="company"
            :label="company"
            :value="company"
          />
        </el-select>
      </div>

      <div class="quick-questions">
        <div class="section-title">{{ getSectionTitle }}</div>
        <div
          v-for="(q, idx) in quickQuestions"
          :key="idx"
          class="quick-item"
          @click="sendMessage(q)"
        >
          {{ q }}
        </div>
      </div>

      <div class="sidebar-footer">
        <input
          type="file"
          ref="fileInputRef"
          accept=".pdf"
          style="display: none"
          @change="handleFileSelect"
        />
        <el-button 
          type="primary" 
          plain 
          class="upload-btn"
          :loading="uploadLoading"
          @click="triggerFileSelect"
        >
          <el-icon><Document /></el-icon>
          {{ uploadLoading ? '解析中...' : '上传财报PDF' }}
        </el-button>
        
        <div v-if="uploadedFile" class="uploaded-file">
          <el-icon><Document /></el-icon>
          <span class="file-name">{{ uploadedFile }}</span>
          <el-tag size="small" type="success">已解析</el-tag>
          <el-button type="danger" size="small" text @click="clearUpload">×</el-button>
        </div>
      </div>
    </aside>

    <!-- 主对话区域 -->
    <main class="chat-main">
      <!-- 欢迎语 -->
      <div v-if="messages.length === 0" class="welcome-section">
        <div class="welcome-icon">
          <el-icon size="80" color="#E53935"><ChatDotRound /></el-icon>
        </div>
        <h2>{{ getWelcomeTitle }}</h2>
        <p>{{ getWelcomeMessage }}</p>
      </div>

      <!-- 消息列表 -->
      <div class="messages-container" ref="messagesContainer">
        <div
          v-for="(msg, idx) in messages"
          :key="idx"
          :class="['message', msg.role]"
        >
          <div class="message-avatar">
            <el-avatar :size="36" :class="msg.role">
              {{ msg.role === 'user' ? '我' : 'AI' }}
            </el-avatar>
          </div>
          <div class="message-content">
            <div class="message-header">
              <span class="sender-name">{{ msg.role === 'user' ? '我' : '智能分析助手' }}</span>
              <span class="message-time">{{ msg.time }}</span>
            </div>
            <div class="message-body" v-html="renderMarkdown(msg.content)"></div>
            <div v-if="msg.sources && msg.sources.length > 0" class="message-sources">
              <div class="sources-title">
                <el-icon><Link /></el-icon>
                参考来源
              </div>
              <div v-for="(src, sIdx) in msg.sources" :key="sIdx" class="source-item">
                {{ src }}
              </div>
            </div>
          </div>
        </div>

        <!-- 加载中 -->
        <div v-if="loading" class="message assistant loading">
          <div class="message-avatar">
            <el-avatar :size="36" class="assistant">AI</el-avatar>
          </div>
          <div class="message-content">
            <div class="loading-dots">
              <span></span><span></span><span></span>
            </div>
            <span class="loading-text">正在分析...</span>
          </div>
        </div>
      </div>

      <!-- 输入区域 -->
      <div class="input-area">
        <el-input
          v-model="inputMessage"
          type="textarea"
          :rows="2"
          :placeholder="getInputPlaceholder"
          resize="none"
          @keyup.enter.exact.prevent="handleSend"
        />
        <el-button
          type="primary"
          size="large"
          :loading="loading"
          @click="handleSend"
          class="send-btn"
        >
          <el-icon v-if="!loading"><Promotion /></el-icon>
          {{ loading ? '分析中...' : '发送' }}
        </el-button>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { marked } from 'marked'
import {
  ChatDotRound, Document, Link, Promotion
} from '@element-plus/icons-vue'
import { getCompanies, agentQuery, parsePdf } from '../api'

const route = useRoute()

const userType = computed(() => route.meta.userType || 'regulator')

const messages = ref([])
const inputMessage = ref('')
const loading = ref(false)
const selectedCompany = ref('')
const uploadedFile = ref('')
const fileInputRef = ref(null)
const messagesContainer = ref(null)
const uploadLoading = ref(false)
const currentFile = ref(null)

const companies = ref([
  '高伟达软件股份有限公司', '工大科雅', '广立微', '广联达', '科蓝软件',
  '昆仑万维', '理工能科', '南网数字', '普联软件', '荣联科技',
  '锐明技术', '润泽科技', '若羽臣', '世纪鼎利', '四方精创',
  '天源迪科', '吴通控股', '亚联发展', '壹网壹创', '中新赛克'
])

const quickQuestions = computed(() => {
  const questions = {
    regulator: [
      '分析高伟达软件的风险',
      '高伟达的研发效率正常吗？',
      '哪些公司存在财务风险？'
    ],
    executive: [
      '诊断我公司的研发效率',
      '和广联达对比，我差在哪？',
      '如何提高人效？'
    ],
    investor: [
      '金融IT板块哪家公司最好？',
      '高伟达和科蓝软件对比',
      '用友网络的估值合理吗？'
    ]
  }
  return questions[userType.value] || questions.regulator
})

const getSectionTitle = computed(() => {
  const titles = {
    regulator: '快捷分析',
    executive: '快捷诊断',
    investor: '快捷查询'
  }
  return titles[userType.value]
})

const getWelcomeTitle = computed(() => {
  const titles = {
    regulator: '监管风险分析助手',
    executive: '企业诊断助手',
    investor: '投资分析助手'
  }
  return titles[userType.value]
})

const getWelcomeMessage = computed(() => {
  const messages = {
    regulator: '您好！我是监管风险分析助手。我可以帮您分析单家企业的财务风险、生成问询函草稿。请选择或直接输入公司名称开始分析。',
    executive: '您好！我是企业诊断助手。请上传您公司的财报PDF，我可以帮您分析研发效率、对比竞品。也可以直接输入公司名称开始分析。',
    investor: '您好！我是投资分析助手。我可以帮您对比同板块公司、筛选投资标的。请直接输入公司名称或板块开始分析。'
  }
  return messages[userType.value]
})

const getInputPlaceholder = computed(() => {
  return '输入您的问题，按Enter发送...'
})

const renderMarkdown = (content) => {
  if (!content) return ''
  return marked(content)
}

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const sendMessage = async (text) => {
  if (!text.trim()) return
  
  messages.value.push({
    role: 'user',
    content: text,
    time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
  })
  
  scrollToBottom()
  
  loading.value = true
  
  try {
    const response = await agentQuery({
      question: text,
      user_type: userType.value,
      company: selectedCompany.value,
      uploaded_pdf: uploadedFile.value
    })
    
    messages.value.push({
      role: 'assistant',
      content: response.data.answer || '抱歉，暂时无法回答您的问题。',
      sources: response.data.sources || [],
      time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    })
  } catch (error) {
    console.error('Query error:', error)
    messages.value.push({
      role: 'assistant',
      content: '抱歉，服务暂时不可用，请稍后重试。',
      time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    })
  } finally {
    loading.value = false
    scrollToBottom()
  }
}

const handleSend = () => {
  sendMessage(inputMessage.value)
  inputMessage.value = ''
}

const beforeUpload = (file) => {
  const isPdf = file.type === 'application/pdf'
  const isLt20M = file.size / 1024 / 1024 < 20

  if (!isPdf) {
    ElMessage.error('只能上传 PDF 文件!')
    return false
  }
  if (!isLt20M) {
    ElMessage.error('文件大小不能超过 20MB!')
    return false
  }
  return true
}

const triggerFileSelect = () => {
  fileInputRef.value?.click()
}

const handleFileSelect = async (event) => {
  const file = event.target.files[0]
  if (!file) return
  
  if (file.type !== 'application/pdf') {
    ElMessage.error('只能上传 PDF 文件!')
    return
  }
  
  if (file.size / 1024 / 1024 > 20) {
    ElMessage.error('文件大小不能超过 20MB!')
    return
  }
  
  currentFile.value = file
  uploadLoading.value = true
  
  try {
    const formData = new FormData()
    formData.append('file', file)
    
    const response = await parsePdf(file)
    
    uploadedFile.value = file.name
    ElMessage.success('PDF解析完成！现在可以开始分析了。')
  } catch (error) {
    console.error('Upload error:', error)
    ElMessage.error('PDF上传失败，请重试')
  } finally {
    uploadLoading.value = false
    if (fileInputRef.value) {
      fileInputRef.value.value = ''
    }
  }
}

const clearUpload = () => {
  uploadedFile.value = ''
  currentFile.value = null
}

onMounted(async () => {
  try {
    const res = await getCompanies()
    if (res.data && res.data.companies) {
      companies.value = res.data.companies
    }
  } catch (e) {
    console.log('使用默认公司列表')
  }
})
</script>

<style scoped>
.agent-chat-container {
  display: flex;
  height: calc(100vh - 64px);
  background: #f5f5f5;
}

.sidebar {
  width: 280px;
  background: #fff;
  border-right: 1px solid #eee;
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.sidebar-header {
  text-align: center;
  padding-bottom: 20px;
  border-bottom: 1px solid #eee;
  margin-bottom: 20px;
}

.sidebar-header h3 {
  margin: 10px 0 0;
  color: #333;
  font-size: 16px;
}

.company-selector {
  margin-bottom: 20px;
}

.company-selector .el-select {
  width: 100%;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #666;
  margin-bottom: 12px;
}

.quick-questions {
  flex: 1;
  overflow-y: auto;
}

.quick-item {
  padding: 12px;
  background: #FFF5F5;
  border-radius: 8px;
  margin-bottom: 8px;
  cursor: pointer;
  font-size: 14px;
  color: #333;
  transition: all 0.3s;
  border: 1px solid transparent;
}

.quick-item:hover {
  background: #FFCDD2;
  border-color: #E53935;
}

.sidebar-footer {
  padding-top: 20px;
  border-top: 1px solid #eee;
}

.pdf-upload {
  width: 100%;
}

.upload-btn {
  width: 100%;
  margin-bottom: 10px;
}

.uploaded-file {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  background: #f0f9eb;
  border-radius: 4px;
  font-size: 12px;
}

.file-name {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.chat-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  padding: 20px;
}

.welcome-section {
  text-align: center;
  padding: 60px 20px;
  background: #fff;
  border-radius: 12px;
  margin-bottom: 20px;
}

.welcome-icon {
  margin-bottom: 20px;
}

.welcome-section h2 {
  color: #333;
  margin-bottom: 12px;
}

.welcome-section p {
  color: #666;
  max-width: 500px;
  margin: 0 auto;
  line-height: 1.6;
}

.messages-container {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background: #fff;
  border-radius: 12px;
  margin-bottom: 20px;
}

.message {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.message.user {
  flex-direction: row-reverse;
}

.message-avatar {
  flex-shrink: 0;
}

.message-avatar .el-avatar {
  font-size: 14px;
}

.message-avatar .user {
  background: #E53935;
}

.message-avatar .assistant {
  background: #f0f0f0;
  color: #666;
}

.message-content {
  max-width: 70%;
}

.message.user .message-content {
  text-align: right;
}

.message-header {
  display: flex;
  gap: 12px;
  margin-bottom: 4px;
  font-size: 12px;
}

.message.user .message-header {
  flex-direction: row-reverse;
}

.sender-name {
  font-weight: 600;
  color: #333;
}

.message-time {
  color: #999;
}

.message-body {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  text-align: left;
}

.message.user .message-body {
  background: #E53935;
  color: #fff;
  border-bottom-right-radius: 4px;
}

.message.assistant .message-body {
  background: #f8f8f8;
  border: 1px solid #FFCDD2;
  border-bottom-left-radius: 4px;
}

.message-sources {
  margin-top: 8px;
  padding: 8px 12px;
  background: #f8f8f8;
  border-radius: 8px;
  font-size: 12px;
}

.sources-title {
  display: flex;
  align-items: center;
  gap: 4px;
  color: #666;
  margin-bottom: 4px;
}

.source-item {
  color: #E53935;
  padding: 2px 0;
}

.loading {
  opacity: 0.7;
}

.loading-dots {
  display: inline-flex;
  gap: 4px;
  padding: 12px 16px;
  background: #f8f8f8;
  border-radius: 12px;
}

.loading-dots span {
  width: 8px;
  height: 8px;
  background: #E53935;
  border-radius: 50%;
  animation: bounce 1.4s infinite ease-in-out both;
}

.loading-dots span:nth-child(1) { animation-delay: -0.32s; }
.loading-dots span:nth-child(2) { animation-delay: -0.16s; }

@keyframes bounce {
  0%, 80%, 100% { transform: scale(0); }
  40% { transform: scale(1); }
}

.loading-text {
  display: block;
  margin-top: 4px;
  font-size: 12px;
  color: #999;
}

.input-area {
  display: flex;
  gap: 12px;
  background: #fff;
  padding: 16px;
  border-radius: 12px;
}

.input-area .el-textarea {
  flex: 1;
}

.send-btn {
  height: auto;
  padding: 0 24px;
}
</style>
