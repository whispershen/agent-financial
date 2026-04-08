<template>
  <div class="page-container">
    <el-row :gutter="24">
      <el-col :span="8">
        <el-card class="query-card">
          <template #header>
            <div class="card-header">
              <el-icon><ChatDotRound /></el-icon>
              <span>RAG 智能问答</span>
            </div>
          </template>
          
          <div class="quick-questions">
            <div class="section-title">快捷问题</div>
            <el-tag
              v-for="(q, index) in quickQuestions"
              :key="index"
              class="quick-tag"
              @click="selectQuickQuestion(q)"
            >
              {{ q }}
            </el-tag>
          </div>
          
          <el-divider />
          
          <div class="query-section">
            <div class="section-title">自定义问题</div>
            <el-input
              v-model="question"
              type="textarea"
              :rows="4"
              placeholder="请输入您的问题，例如：某公司的研发投入情况如何？"
              maxlength="500"
              show-word-limit
              @keyup.enter.ctrl="submitQuery"
            />
            <div class="query-actions">
              <el-button
                type="primary"
                :loading="loading"
                @click="submitQuery"
                :disabled="!question.trim()"
                size="large"
              >
                <el-icon><Position /></el-icon>
                提交问题
              </el-button>
              <el-button @click="clearQuery" size="large">
                <el-icon><RefreshRight /></el-icon>
                清空
              </el-button>
            </div>
          </div>
        </el-card>
        
        <el-card class="history-card" v-if="history.length > 0">
          <template #header>
            <div class="card-header">
              <el-icon><Clock /></el-icon>
              <span>历史记录</span>
              <el-button type="text" @click="clearHistory" style="margin-left: auto;">清空</el-button>
            </div>
          </template>
          <div class="history-list">
            <div
              v-for="(item, index) in history"
              :key="index"
              class="history-item"
              @click="loadHistory(item)"
            >
              <div class="history-question">{{ item.question }}</div>
              <div class="history-time">{{ item.time }}</div>
            </div>
          </div>
        </el-card>
        
        <el-card class="tips-card">
          <template #header>
            <div class="card-header">
              <el-icon><InfoFilled /></el-icon>
              <span>使用提示</span>
            </div>
          </template>
          <ul class="tips-list">
            <li>可询问企业财务指标、研发投入、风险分析等问题</li>
            <li>支持多轮对话，可针对上一回答追问</li>
            <li>系统会从已入库的年报中检索相关信息</li>
            <li>按 Ctrl+Enter 快速提交问题</li>
          </ul>
        </el-card>
      </el-col>
      
      <el-col :span="16">
        <el-card v-if="result" class="result-card">
          <template #header>
            <div class="card-header">
              <el-icon><Document /></el-icon>
              <span>回答结果</span>
              <el-button type="text" @click="copyAnswer" style="margin-left: auto;">
                <el-icon><CopyDocument /></el-icon>
                复制
              </el-button>
            </div>
          </template>
          
          <div class="answer-section">
            <el-alert
              :title="currentQuestion"
              type="info"
              :closable="false"
              show-icon
            />
            
            <div class="answer-content">
              <h4>答案</h4>
              <div class="answer-text">{{ result.answer }}</div>
            </div>
            
            <el-divider v-if="result.sources && result.sources.length > 0" />
            
            <div v-if="result.sources && result.sources.length > 0" class="sources-section">
              <h4>
                <el-icon><Link /></el-icon>
                引用来源
              </h4>
              <el-table :data="result.sources" stripe size="small" max-height="300">
                <el-table-column prop="source" label="来源文件" min-width="150">
                  <template #default="scope">
                    <el-icon><Document /></el-icon>
                    {{ scope.row.source }}
                  </template>
                </el-table-column>
                <el-table-column prop="page" label="页码" width="80" />
                <el-table-column prop="content" label="相关内容" show-overflow-tooltip />
              </el-table>
            </div>
            
            <div class="feedback-section">
              <span class="feedback-label">评价回答：</span>
              <el-button-group>
                <el-button type="success" @click="submitFeedback('good')">
                  <el-icon><CircleCheck /></el-icon>
                  有帮助
                </el-button>
                <el-button type="warning" @click="submitFeedback('medium')">
                  <el-icon><CircleCheckFilled /></el-icon>
                  一般
                </el-button>
                <el-button type="danger" @click="submitFeedback('bad')">
                  <el-icon><CircleClose /></el-icon>
                  不满意
                </el-button>
              </el-button-group>
            </div>
          </div>
        </el-card>
        
        <el-card v-if="!result && !loading" class="empty-card">
          <div class="empty-content">
            <el-icon :size="80" color="#c0c4cc"><ChatLineSquare /></el-icon>
            <h3>智能问答助手</h3>
            <p>请在左侧输入您的问题</p>
            <div class="suggestions">
              <p>您可以询问：</p>
              <ul>
                <li>投资建议 - "哪家药企最值得投资？"</li>
                <li>运营策略 - "企业如何调整运营策略？"</li>
                <li>风险预警 - "哪些企业存在财务风险？"</li>
                <li>财务数据 - "高伟达的营收和净利润？"</li>
                <li>行业对比 - "哪家公司的利润率最高？"</li>
                <li>趋势预测 - "软件行业未来发展趋势？"</li>
                <li>综合分析 - "高伟达的综合财务分析"</li>
              </ul>
            </div>
          </div>
        </el-card>
        
        <el-card v-if="loading" class="loading-card">
          <div class="loading-content">
            <el-icon class="loading-icon"><Loading /></el-icon>
            <p>正在检索并分析...</p>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { askQuestion } from '../api'
import {
  ChatDotRound, Position, RefreshRight, Clock, InfoFilled,
  Document, Link, CopyDocument, CircleCheck, CircleCheckFilled,
  CircleClose, ChatLineSquare, Loading
} from '@element-plus/icons-vue'

const question = ref('')
const loading = ref(false)
const result = ref(null)
const currentQuestion = ref('')
const history = ref([])

const quickQuestions = [
  // 投资建议类
  '高伟达的投资价值如何？',
  '哪家药企最值得投资？',
  
  // 运营策略类
  '高伟达应该如何调整运营策略？',
  '企业如何提升研发效率？',
  
  // 风险预警类
  '哪些企业存在财务风险？',
  '高伟达的债务风险如何？',
  
  // 财务数据类
  '高伟达的营收和净利润是多少？',
  '各公司的研发投入占比如何？',
  
  // 行业对比类
  '哪家公司的利润率最高？',
  '各企业财务指标对比分析',
  
  // 趋势预测类
  '软件行业未来发展趋势如何？',
  '高伟达的增长趋势预测',
  
  // 综合分析类
  '高伟达的综合财务分析报告',
  '软件行业整体表现如何？'
]

const selectQuickQuestion = (q) => {
  question.value = q
}

const submitQuery = async () => {
  if (!question.value.trim()) {
    ElMessage.warning('请输入问题')
    return
  }
  
  loading.value = true
  result.value = null
  currentQuestion.value = question.value.trim()
  
  try {
    const response = await askQuestion({ question: currentQuestion.value })
    result.value = response.data
    
    history.value.unshift({
      question: currentQuestion.value,
      time: new Date().toLocaleTimeString('zh-CN'),
      result: result.value
    })
    
    if (history.value.length > 10) {
      history.value.pop()
    }
    
    ElMessage.success('查询完成')
  } catch (error) {
    ElMessage.error('查询失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    loading.value = false
  }
}

const clearQuery = () => {
  question.value = ''
  result.value = null
}

const clearHistory = () => {
  history.value = []
  ElMessage.success('历史记录已清空')
}

const loadHistory = (item) => {
  question.value = item.question
  result.value = item.result
  currentQuestion.value = item.question
}

const copyAnswer = () => {
  if (result.value?.answer) {
    navigator.clipboard.writeText(result.value.answer)
    ElMessage.success('答案已复制到剪贴板')
  }
}

const submitFeedback = (type) => {
  const feedbackText = {
    good: '感谢您的反馈',
    medium: '感谢您的反馈，我们会继续优化',
    bad: '感谢您的反馈，我们将改进回答质量'
  }
  ElMessage.success(feedbackText[type])
}
</script>

<style scoped>
.query-card,
.history-card,
.tips-card {
  margin-bottom: 20px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.quick-questions {
  margin-bottom: 16px;
}

.quick-tag {
  margin-right: 8px;
  margin-bottom: 8px;
  cursor: pointer;
}

.quick-tag:hover {
  opacity: 0.8;
}

.query-section {
  margin-top: 16px;
}

.query-actions {
  display: flex;
  justify-content: center;
  gap: 16px;
  margin-top: 20px;
}

.history-list {
  max-height: 200px;
  overflow-y: auto;
}

.history-item {
  padding: 10px;
  border-bottom: 1px solid #ebeef5;
  cursor: pointer;
  transition: background 0.3s;
}

.history-item:hover {
  background: #f5f7fa;
}

.history-item:last-child {
  border-bottom: none;
}

.history-question {
  font-size: 14px;
  color: #606266;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-time {
  font-size: 12px;
  color: #c0c4cc;
  margin-top: 4px;
}

.tips-list {
  margin: 0;
  padding-left: 20px;
  color: #606266;
  font-size: 14px;
  line-height: 2;
}

.result-card {
  margin-bottom: 20px;
}

.answer-section {
  padding: 10px 0;
}

.answer-content {
  margin-top: 20px;
}

.answer-content h4 {
  color: #303133;
  margin-bottom: 12px;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.answer-text {
  line-height: 1.8;
  color: #606266;
  white-space: pre-wrap;
  padding: 20px;
  background: linear-gradient(135deg, #f5f7fa 0%, #e4e8f0 100%);
  border-radius: 12px;
  font-size: 15px;
}

.sources-section {
  margin-top: 20px;
}

.sources-section h4 {
  color: #303133;
  margin-bottom: 12px;
  font-size: 16px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.feedback-section {
  margin-top: 24px;
  padding-top: 16px;
  border-top: 1px solid #ebeef5;
  display: flex;
  align-items: center;
}

.feedback-label {
  color: #909399;
  margin-right: 12px;
}

.empty-card {
  min-height: 400px;
}

.empty-content {
  text-align: center;
  padding: 60px 20px;
}

.empty-content h3 {
  margin-top: 20px;
  color: #606266;
}

.empty-content p {
  color: #c0c4cc;
  margin-top: 8px;
}

.suggestions {
  margin-top: 30px;
  text-align: left;
  max-width: 400px;
  margin-left: auto;
  margin-right: auto;
  background: #f5f7fa;
  padding: 20px;
  border-radius: 12px;
}

.suggestions p {
  color: #606266;
  font-weight: 500;
}

.suggestions ul {
  margin-top: 12px;
  padding-left: 20px;
  color: #909399;
  line-height: 2;
}

.loading-card {
  min-height: 300px;
}

.loading-content {
  text-align: center;
  padding: 60px 20px;
}

.loading-icon {
  font-size: 48px;
  color: #409eff;
  animation: rotate 1s linear infinite;
}

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
</style>
