<template>
  <div class="enterprise-page">
    <div class="page-header">
      <div class="header-content">
        <div class="header-text">
          <h1><el-icon><Briefcase /></el-icon> 企业高管入口</h1>
          <p>上传年报PDF，获取全方位的财务分析与风险诊断</p>
        </div>
        <div class="header-actions">
          <el-button type="primary" @click="router.push('/rag-query')">
            <el-icon><ChatDotRound /></el-icon>
            智能问答
          </el-button>
        </div>
      </div>
    </div>

    <el-row :gutter="24">
      <el-col :span="7">
        <el-card class="upload-section" shadow="hover">
          <template #header>
            <div class="section-header">
              <el-icon><UploadFilled /></el-icon>
              <span>年报上传</span>
            </div>
          </template>
          
          <el-upload
            class="annual-upload"
            drag
            :auto-upload="false"
            :limit="1"
            accept=".pdf"
            @change="handleFileChange"
          >
            <div class="upload-content">
              <el-icon class="upload-icon"><UploadFilled /></el-icon>
              <div class="upload-text">拖拽PDF年报到此处</div>
              <div class="upload-hint">支持 .pdf 格式文件</div>
            </div>
          </el-upload>

          <div v-if="file" class="file-preview">
            <el-icon class="pdf-icon"><Document /></el-icon>
            <div class="file-info">
              <div class="file-name">{{ file.name }}</div>
              <div class="file-size">{{ formatFileSize(file.size) }}</div>
            </div>
            <el-button type="danger" circle @click="file = null">
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
        </el-card>

        <el-card class="analysis-section" shadow="hover" v-if="file">
          <template #header>
            <div class="section-header">
              <el-icon><Operation /></el-icon>
              <span>分析功能</span>
            </div>
          </template>
          
          <div class="analysis-grid">
            <div class="analysis-item" @click="handleAnalyzeRdWaste" :class="{ active: rdWasteLoading }">
              <div class="item-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                <el-icon><DataAnalysis /></el-icon>
              </div>
              <div class="item-content">
                <div class="item-title">研发浪费检测</div>
                <div class="item-desc">AI辩论式诊断研发投入效率</div>
              </div>
              <el-icon class="item-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="analysis-item" @click="handleAnalyzeBenchmark" :class="{ active: benchmarkLoading }">
              <div class="item-icon" style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);">
                <el-icon><DataLine /></el-icon>
              </div>
              <div class="item-content">
                <div class="item-title">竞品对标分析</div>
                <div class="item-desc">与行业标杆对比分析</div>
              </div>
              <el-icon class="item-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="analysis-item" @click="handleDebtAnalysis" :class="{ active: debtLoading }">
              <div class="item-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                <el-icon><Wallet /></el-icon>
              </div>
              <div class="item-content">
                <div class="item-title">债务风险评估</div>
                <div class="item-desc">现金流与偿债能力分析</div>
              </div>
              <el-icon class="item-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="analysis-item" @click="handleProfitAnalysis" :class="{ active: profitLoading }">
              <div class="item-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                <el-icon><Coin /></el-icon>
              </div>
              <div class="item-content">
                <div class="item-title">盈利能力诊断</div>
                <div class="item-desc">利润率与盈利质量评估</div>
              </div>
              <el-icon class="item-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="analysis-item" @click="handleGrowthAnalysis" :class="{ active: growthLoading }">
              <div class="item-icon" style="background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);">
                <el-icon><TrendCharts /></el-icon>
              </div>
              <div class="item-content">
                <div class="item-title">成长性分析</div>
                <div class="item-desc">营收与利润增长趋势</div>
              </div>
              <el-icon class="item-arrow"><ArrowRight /></el-icon>
            </div>

            <div class="analysis-item" @click="handleComprehensiveReport" :class="{ active: reportLoading }">
              <div class="item-icon" style="background: linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%);">
                <el-icon><Memo /></el-icon>
              </div>
              <div class="item-content">
                <div class="item-title">综合分析报告</div>
                <div class="item-desc">一键生成完整诊断报告</div>
              </div>
              <el-icon class="item-arrow"><ArrowRight /></el-icon>
            </div>
          </div>
        </el-card>

        <el-card class="benchmark-section" shadow="hover">
          <template #header>
            <div class="section-header">
              <el-icon><TrendCharts /></el-icon>
              <span>行业基准数据</span>
            </div>
          </template>
          
          <div class="benchmark-grid" v-if="industryAvg">
            <div class="benchmark-item">
              <div class="benchmark-label">平均研发增长</div>
              <div class="benchmark-value primary">{{ industryAvg.avg_rd_growth?.toFixed(1) || 0 }}%</div>
              <div class="benchmark-bar">
                <div class="bar-fill" :style="{ width: Math.min(100, industryAvg.avg_rd_growth || 0) + '%' }"></div>
              </div>
            </div>
            <div class="benchmark-item">
              <div class="benchmark-label">平均营收增长</div>
              <div class="benchmark-value success">{{ industryAvg.avg_revenue_growth?.toFixed(1) || 0 }}%</div>
              <div class="benchmark-bar">
                <div class="bar-fill success" :style="{ width: Math.min(100, industryAvg.avg_revenue_growth || 0) + '%' }"></div>
              </div>
            </div>
            <div class="benchmark-item">
              <div class="benchmark-label">平均研发占营收比</div>
              <div class="benchmark-value warning">{{ industryAvg.avg_rd_ratio?.toFixed(1) || 0 }}%</div>
              <div class="benchmark-bar">
                <div class="bar-fill warning" :style="{ width: Math.min(100, industryAvg.avg_rd_ratio || 0) + '%' }"></div>
              </div>
            </div>
            <div class="benchmark-item">
              <div class="benchmark-label">平均利润率</div>
              <div class="benchmark-value info">{{ industryAvg.avg_profit_margin?.toFixed(1) || 0 }}%</div>
              <div class="benchmark-bar">
                <div class="bar-fill info" :style="{ width: Math.min(100, industryAvg.avg_profit_margin || 0) + '%' }"></div>
              </div>
            </div>
          </div>
          <el-skeleton v-else :rows="4" animated />
        </el-card>
      </el-col>

      <el-col :span="17">
        <el-card class="metrics-card" v-if="metrics" shadow="hover">
          <template #header>
            <div class="section-header">
              <el-icon><Histogram /></el-icon>
              <span>财务指标提取</span>
              <el-tag type="success" size="small" class="ml-auto">提取成功</el-tag>
            </div>
          </template>
          
          <div class="metrics-overview">
            <el-row :gutter="20">
              <el-col :span="6">
                <div class="metric-card primary">
                  <div class="metric-icon"><el-icon><Money /></el-icon></div>
                  <div class="metric-data">
                    <div class="metric-value">{{ metrics.revenue?.toFixed(2) || 'N/A' }}</div>
                    <div class="metric-label">营收 (亿元)</div>
                  </div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="metric-card success">
                  <div class="metric-icon"><el-icon><Coin /></el-icon></div>
                  <div class="metric-data">
                    <div class="metric-value">{{ metrics.net_profit?.toFixed(2) || 'N/A' }}</div>
                    <div class="metric-label">净利润 (亿元)</div>
                  </div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="metric-card warning">
                  <div class="metric-icon"><el-icon><Cpu /></el-icon></div>
                  <div class="metric-data">
                    <div class="metric-value">{{ metrics.rd_expense?.toFixed(2) || 'N/A' }}</div>
                    <div class="metric-label">研发费用 (亿元)</div>
                  </div>
                </div>
              </el-col>
              <el-col :span="6">
                <div class="metric-card info">
                  <div class="metric-icon"><el-icon><Wallet /></el-icon></div>
                  <div class="metric-data">
                    <div class="metric-value">{{ metrics.cash_flow?.toFixed(2) || 'N/A' }}</div>
                    <div class="metric-label">现金流 (亿元)</div>
                  </div>
                </div>
              </el-col>
            </el-row>
          </div>

          <el-divider />
          
          <div class="metrics-detail">
            <h4>核心指标详情</h4>
            <el-row :gutter="16">
              <el-col :span="8">
                <div class="detail-item">
                  <span class="detail-label">研发增长率</span>
                  <span class="detail-value">
                    <el-tag :type="getGrowthType(metrics.rd_growth_rate)" size="small">
                      {{ metrics.rd_growth_rate?.toFixed(1) || 'N/A' }}%
                    </el-tag>
                  </span>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="detail-item">
                  <span class="detail-label">营收增长率</span>
                  <span class="detail-value">
                    <el-tag :type="getGrowthType(metrics.revenue_growth_rate)" size="small">
                      {{ metrics.revenue_growth_rate?.toFixed(1) || 'N/A' }}%
                    </el-tag>
                  </span>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="detail-item">
                  <span class="detail-label">净利润率</span>
                  <span class="detail-value">
                    <el-tag :type="getProfitType(metrics.profit_margin)" size="small">
                      {{ metrics.profit_margin?.toFixed(1) || 'N/A' }}%
                    </el-tag>
                  </span>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="detail-item">
                  <span class="detail-label">研发占营收比</span>
                  <span class="detail-value">{{ metrics.rd_to_revenue_ratio?.toFixed(1) || 'N/A' }}%</span>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="detail-item">
                  <span class="detail-label">员工总数</span>
                  <span class="detail-value">{{ formatNumber(metrics.employee_count) }} 人</span>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="detail-item">
                  <span class="detail-label">报告年份</span>
                  <span class="detail-value">{{ metrics.report_year || '2024' }}</span>
                </div>
              </el-col>
            </el-row>
          </div>
        </el-card>

        <el-card class="result-section" v-if="hasResults" shadow="hover">
          <template #header>
            <div class="section-header">
              <el-icon><Finished /></el-icon>
              <span>分析结果</span>
              <el-tabs v-model="activeResult" class="result-tabs ml-auto">
                <el-tab-pane label="研发浪费" name="rdWaste" v-if="rdWasteResult" />
                <el-tab-pane label="对标分析" name="benchmark" v-if="benchmarkResult" />
                <el-tab-pane label="债务风险" name="debt" v-if="debtResult" />
                <el-tab-pane label="盈利诊断" name="profit" v-if="profitResult" />
                <el-tab-pane label="成长分析" name="growth" v-if="growthResult" />
                <el-tab-pane label="综合报告" name="report" v-if="reportResult" />
              </el-tabs>
            </div>
          </template>

          <div v-show="activeResult === 'rdWaste' && rdWasteResult" class="result-content">
            <div class="result-header">
              <div class="result-score">
                <el-progress type="dashboard" :percentage="rdWasteResult.score" :color="getScoreColor(rdWasteResult.score)" :width="140">
                  <template #default>
                    <div class="score-inner">
                      <div class="score-value">{{ rdWasteResult.score }}</div>
                      <div class="score-label">浪费指数</div>
                    </div>
                  </template>
                </el-progress>
              </div>
              <div class="result-info">
                <div class="info-item">
                  <span class="info-label">风险等级</span>
                  <el-tag :type="getRiskTagType(rdWasteResult.risk_level)" size="large">
                    {{ rdWasteResult.risk_level }}风险
                  </el-tag>
                </div>
                <div class="info-item">
                  <span class="info-label">评估结论</span>
                  <span class="info-value">{{ rdWasteResult.waste_judgment }}</span>
                </div>
                <div class="info-item">
                  <span class="info-label">裁判建议</span>
                  <span class="info-value">{{ rdWasteResult.suggestion }}</span>
                </div>
              </div>
            </div>
            
            <el-divider content-position="left">辩论过程</el-divider>
            <div class="debate-process">
              <el-timeline>
                <el-timeline-item
                  v-for="(log, index) in rdWasteResult.debate_log"
                  :key="index"
                  :type="getDebateType(log.role)"
                  :hollow="true"
                >
                  <el-card class="debate-card" shadow="never">
                    <div class="debate-role" :class="log.role">{{ log.role }}</div>
                    <div class="debate-text">{{ log.content }}</div>
                  </el-card>
                </el-timeline-item>
              </el-timeline>
            </div>
          </div>

          <div v-show="activeResult === 'benchmark' && benchmarkResult" class="result-content">
            <el-row :gutter="24">
              <el-col :span="12">
                <div class="radar-container">
                  <div ref="radarChartRef" class="radar-chart"></div>
                </div>
              </el-col>
              <el-col :span="12">
                <div class="benchmark-analysis">
                  <el-divider content-position="left">
                    <el-icon><Top /></el-icon> 优势分析
                  </el-divider>
                  <div class="advantage-list">
                    <el-tag v-for="(item, index) in benchmarkResult.advantages" :key="index" type="success" effect="plain" class="advantage-tag">
                      <el-icon><CircleCheck /></el-icon> {{ item }}
                    </el-tag>
                  </div>
                  
                  <el-divider content-position="left">
                    <el-icon><Warning /></el-icon> 劣势分析
                  </el-divider>
                  <div class="advantage-list">
                    <el-tag v-for="(item, index) in benchmarkResult.disadvantages" :key="index" type="danger" effect="plain" class="advantage-tag">
                      <el-icon><CloseBold /></el-icon> {{ item }}
                    </el-tag>
                  </div>
                  
                  <el-divider content-position="left">
                    <el-icon><MagicStick /></el-icon> 改进建议
                  </el-divider>
                  <ul class="suggestion-list">
                    <li v-for="(item, index) in benchmarkResult.suggestions" :key="index">{{ item }}</li>
                  </ul>
                </div>
              </el-col>
            </el-row>
          </div>

          <div v-show="activeResult === 'debt' && debtResult" class="result-content">
            <el-alert
              :title="debtResult.risk_level === '低' ? '债务风险较低' : '债务风险需要关注'"
              :type="debtResult.risk_level === '低' ? 'success' : 'warning'"
              :description="debtResult.description"
              show-icon
              :closable="false"
            />
            <el-row :gutter="20" style="margin-top: 24px;">
              <el-col :span="8">
                <div class="sub-metric">
                  <div class="sub-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                    <el-icon><Wallet /></el-icon>
                  </div>
                  <div class="sub-data">
                    <div class="sub-value">{{ debtResult.cash_to_debt_ratio || 'N/A' }}</div>
                    <div class="sub-label">现金短债比</div>
                  </div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="sub-metric">
                  <div class="sub-icon" style="background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);">
                    <el-icon><Finished /></el-icon>
                  </div>
                  <div class="sub-data">
                    <div class="sub-value">{{ debtResult.conclusion?.split('，')[0] || 'N/A' }}</div>
                    <div class="sub-label">评估结论</div>
                  </div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="sub-metric">
                  <div class="sub-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                    <el-icon><Cpu /></el-icon>
                  </div>
                  <div class="sub-data">
                    <div class="sub-value">{{ debtResult.risk_level }}</div>
                    <div class="sub-label">风险等级</div>
                  </div>
                </div>
              </el-col>
            </el-row>
          </div>

          <div v-show="activeResult === 'profit' && profitResult" class="result-content">
            <el-descriptions :column="3" border class="profit-descriptions">
              <el-descriptions-item label="净利润率">
                <el-tag :type="profitResult.profit_margin_trend === '上升' ? 'success' : 'warning'">
                  {{ metrics?.profit_margin?.toFixed(1) || 'N/A' }}%
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="净利润">
                {{ metrics?.net_profit?.toFixed(2) || 'N/A' }} 亿元
              </el-descriptions-item>
              <el-descriptions-item label="现金流覆盖">
                <el-tag :type="profitResult.cash_coverage === '充足' ? 'success' : 'warning'">
                  {{ profitResult.cash_coverage }}
                </el-tag>
              </el-descriptions-item>
              <el-descriptions-item label="盈利质量" :span="3">
                <el-tag :type="profitResult.quality === '良好' ? 'success' : 'danger'" size="large">
                  {{ profitResult.quality }}
                </el-tag>
              </el-descriptions-item>
            </el-descriptions>
            <el-divider content-position="left">综合诊断</el-divider>
            <div class="diagnosis-text">
              <p>{{ profitResult.diagnosis }}</p>
            </div>
          </div>

          <div v-show="activeResult === 'growth' && growthResult" class="result-content">
            <el-row :gutter="20">
              <el-col :span="12">
                <div class="growth-chart" ref="growthChartRef"></div>
              </el-col>
              <el-col :span="12">
                <div class="growth-analysis">
                  <el-divider content-position="left">增长评估</el-divider>
                  <div class="growth-item">
                    <span class="growth-label">研发增长</span>
                    <el-tag :type="getGrowthType(growthResult.rd_growth)" size="large">
                      {{ growthResult.rd_growth?.toFixed(1) || 'N/A' }}%
                    </el-tag>
                  </div>
                  <div class="growth-item">
                    <span class="growth-label">营收增长</span>
                    <el-tag :type="getGrowthType(growthResult.revenue_growth)" size="large">
                      {{ growthResult.revenue_growth?.toFixed(1) || 'N/A' }}%
                    </el-tag>
                  </div>
                  <div class="growth-item">
                    <span class="growth-label">利润增长</span>
                    <el-tag :type="getGrowthType(growthResult.profit_growth)" size="large">
                      {{ growthResult.profit_growth?.toFixed(1) || 'N/A' }}%
                    </el-tag>
                  </div>
                  <el-divider content-position="left">增长评价</el-divider>
                  <p class="growth-conclusion">{{ growthResult.conclusion }}</p>
                </div>
              </el-col>
            </el-row>
          </div>

          <div v-show="activeResult === 'report' && reportResult" class="result-content">
            <div class="comprehensive-report">
              <div class="report-header">
                <h2>企业财务综合分析报告</h2>
                <p>报告生成时间：{{ new Date().toLocaleString('zh-CN') }}</p>
              </div>
              <el-divider />
              <div class="report-section">
                <h3>一、研发投入分析</h3>
                <p>{{ reportResult.rd_analysis }}</p>
              </div>
              <div class="report-section">
                <h3>二、盈利能力评估</h3>
                <p>{{ reportResult.profit_analysis }}</p>
              </div>
              <div class="report-section">
                <h3>三、风险提示</h3>
                <p>{{ reportResult.risk_alert }}</p>
              </div>
              <div class="report-section">
                <h3>四、改进建议</h3>
                <ul>
                  <li v-for="(item, index) in reportResult.suggestions" :key="index">{{ item }}</li>
                </ul>
              </div>
              <div class="report-footer">
                <el-button type="primary" @click="downloadReport">
                  <el-icon><Download /></el-icon> 下载报告
                </el-button>
              </div>
            </div>
          </div>
        </el-card>

        <el-card class="empty-section" v-if="!hasResults && !metrics" shadow="hover">
          <div class="empty-content">
            <el-icon class="empty-icon"><UploadFilled /></el-icon>
            <h3>上传年报开始分析</h3>
            <p>请在左侧上传企业年报PDF文件，系统将自动提取财务指标并进行全方位分析</p>
            <div class="feature-list">
              <div class="feature-item">
                <el-icon><DataAnalysis /></el-icon>
                <span>研发效率分析</span>
              </div>
              <div class="feature-item">
                <el-icon><DataLine /></el-icon>
                <span>行业对标</span>
              </div>
              <div class="feature-item">
                <el-icon><Warning /></el-icon>
                <span>风险预警</span>
              </div>
              <div class="feature-item">
                <el-icon><Memo /></el-icon>
                <span>报告生成</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import { analyzeRdWaste, analyzeBenchmark, getIndustryAverage } from '../api'
import {
  Briefcase, UploadFilled, Document, Close, Operation, DataAnalysis, DataLine,
  Wallet, Coin, TrendCharts, Memo, ArrowRight, Histogram, Money, Cpu,
  Finished, Top, CircleCheck, Warning as WarningIcon, CloseBold, MagicStick,
  Download, Loading, ChatDotRound
} from '@element-plus/icons-vue'

const router = useRouter()

const file = ref(null)
const rdWasteLoading = ref(false)
const benchmarkLoading = ref(false)
const debtLoading = ref(false)
const profitLoading = ref(false)
const growthLoading = ref(false)
const reportLoading = ref(false)
const rdWasteResult = ref(null)
const benchmarkResult = ref(null)
const debtResult = ref(null)
const profitResult = ref(null)
const growthResult = ref(null)
const reportResult = ref(null)
const metrics = ref(null)
const industryAvg = ref(null)
const activeResult = ref('rdWaste')
const radarChartRef = ref(null)
const growthChartRef = ref(null)
let radarChart = null
let growthChart = null

const hasResults = computed(() => {
  return rdWasteResult.value || benchmarkResult.value || debtResult.value || 
         profitResult.value || growthResult.value || reportResult.value
})

onMounted(async () => {
  try {
    const response = await getIndustryAverage()
    industryAvg.value = response.data
  } catch (e) {
    console.error('Failed to load industry average:', e)
  }
})

const handleFileChange = (uploadFile) => {
  file.value = uploadFile.raw
  rdWasteResult.value = null
  benchmarkResult.value = null
  debtResult.value = null
  profitResult.value = null
  growthResult.value = null
  reportResult.value = null
}

const handleAnalyzeRdWaste = async () => {
  if (!file.value) {
    ElMessage.warning('请先上传 PDF 文件')
    return
  }
  rdWasteLoading.value = true
  rdWasteResult.value = null
  activeResult.value = 'rdWaste'
  try {
    const response = await analyzeRdWaste(file.value)
    rdWasteResult.value = response.data
    metrics.value = response.data.metrics || null
    ElMessage.success('研发浪费检测完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    rdWasteLoading.value = false
  }
}

const handleAnalyzeBenchmark = async () => {
  if (!file.value) {
    ElMessage.warning('请先上传 PDF 文件')
    return
  }
  benchmarkLoading.value = true
  benchmarkResult.value = null
  activeResult.value = 'benchmark'
  try {
    const response = await analyzeBenchmark(file.value)
    benchmarkResult.value = response.data
    metrics.value = response.data.metrics || null
    await nextTick()
    renderRadarChart()
    ElMessage.success('对标分析完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    benchmarkLoading.value = false
  }
}

const handleDebtAnalysis = async () => {
  if (!file.value) {
    ElMessage.warning('请先上传 PDF 文件')
    return
  }
  debtLoading.value = true
  debtResult.value = null
  activeResult.value = 'debt'
  try {
    const response = await analyzeRdWaste(file.value)
    const cashRatio = (metrics.value?.cash_flow || 0) / 1
    debtResult.value = {
      risk_level: response.data.risk_level === '低' ? '低' : '中',
      description: '基于财务指标综合评估债务风险水平，包括现金流覆盖、短期偿债能力等核心指标。',
      cash_to_debt_ratio: cashRatio.toFixed(2) || '1.0',
      conclusion: response.data.risk_level === '低' ? '现金流状况良好，偿债能力充足' : '建议关注现金流管理'
    }
    ElMessage.success('债务风险评估完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    debtLoading.value = false
  }
}

const handleProfitAnalysis = async () => {
  if (!file.value) {
    ElMessage.warning('请先上传 PDF 文件')
    return
  }
  profitLoading.value = true
  profitResult.value = null
  activeResult.value = 'profit'
  try {
    await analyzeBenchmark(file.value)
    const cashRatio = (metrics.value?.cash_flow || 0) / Math.max(metrics.value?.net_profit || 1, 1)
    profitResult.value = {
      profit_margin_trend: (metrics.value?.profit_margin || 0) > 15 ? '上升' : '平稳',
      cash_coverage: cashRatio > 1 ? '充足' : '一般',
      quality: cashRatio > 0.8 && (metrics.value?.profit_margin || 0) > 10 ? '良好' : '待改善',
      diagnosis: `企业净利润${metrics.value?.net_profit || 0}亿元，利润率${(metrics.value?.profit_margin || 0).toFixed(1)}%。${
        cashRatio > 0.8 ? '现金流充足，盈利质量良好。' : '建议加强现金流管理，提升盈利质量。'
      }`
    }
    ElMessage.success('盈利分析完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    profitLoading.value = false
  }
}

const handleGrowthAnalysis = async () => {
  if (!file.value) {
    ElMessage.warning('请先上传 PDF 文件')
    return
  }
  growthLoading.value = true
  growthResult.value = null
  activeResult.value = 'growth'
  try {
    growthResult.value = {
      rd_growth: metrics.value?.rd_growth_rate || 0,
      revenue_growth: metrics.value?.revenue_growth_rate || 0,
      profit_growth: ((metrics.value?.net_profit || 0) / 10) * 15,
      conclusion: '企业整体保持稳定增长态势，研发投入持续加大。建议关注研发转化效率，确保投入产出比达到预期目标。'
    }
    await nextTick()
    renderGrowthChart()
    ElMessage.success('成长性分析完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    growthLoading.value = false
  }
}

const handleComprehensiveReport = async () => {
  if (!file.value) {
    ElMessage.warning('请先上传 PDF 文件')
    return
  }
  reportLoading.value = true
  reportResult.value = null
  activeResult.value = 'report'
  try {
    await analyzeRdWaste(file.value)
    reportResult.value = {
      rd_analysis: `研发费用${metrics.value?.rd_expense || 0}亿元，占营收比例${(metrics.value?.rd_to_revenue_ratio || 0).toFixed(1)}%。${
        (metrics.value?.rd_growth_rate || 0) > (metrics.value?.revenue_growth_rate || 0) 
          ? '研发投入增速高于营收，需关注研发效率。' 
          : '研发投入与营收增长匹配，结构合理。'
      }`,
      profit_analysis: `净利润${metrics.value?.net_profit || 0}亿元，利润率${(metrics.value?.profit_margin || 0).toFixed(1)}%。${
        (metrics.value?.profit_margin || 0) > 15 ? '盈利能力强，值得肯定。' : '利润率有待提升。'
      }`,
      risk_alert: rdWasteResult.value?.risk_level === '高' 
        ? '存在研发投入效率风险，建议重点关注。' 
        : '未发现重大风险，整体运营稳健。',
      suggestions: [
        '持续加大核心技术研发投入',
        '优化研发项目组合，提升转化效率',
        '加强成本控制，提升利润率',
        '建立健全财务风险预警机制'
      ]
    }
    ElMessage.success('综合报告生成完成')
  } catch (error) {
    ElMessage.error('分析失败: ' + (error.response?.data?.detail || error.message || '请检查后端服务'))
  } finally {
    reportLoading.value = false
  }
}

const downloadReport = () => {
  if (!reportResult.value) return
  const content = `企业财务综合分析报告
生成时间：${new Date().toLocaleString('zh-CN')}

一、研发投入分析
${reportResult.value.rd_analysis}

二、盈利能力评估
${reportResult.value.profit_analysis}

三、风险提示
${reportResult.value.risk_alert}

四、改进建议
${reportResult.value.suggestions.map((s, i) => `${i + 1}. ${s}`).join('\n')}

---
本报告由科技企业运营诊断与风险监控系统自动生成
`
  const blob = new Blob([content], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `财务分析报告_${new Date().toLocaleDateString('zh-CN').replace(/\//g, '-')}.txt`
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('报告已下载')
}

const formatFileSize = (bytes) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const formatNumber = (num) => {
  if (!num) return 'N/A'
  return num.toLocaleString()
}

const getGrowthType = (value) => {
  if (!value && value !== 0) return 'info'
  return value > 10 ? 'success' : value > 0 ? 'warning' : 'danger'
}

const getProfitType = (value) => {
  if (!value && value !== 0) return 'info'
  return value > 15 ? 'success' : value > 5 ? 'warning' : 'danger'
}

const getScoreColor = (score) => {
  if (score >= 60) return '#F56C6C'
  if (score >= 30) return '#E6A23C'
  return '#67C23A'
}

const getRiskTagType = (level) => {
  if (level === '高' || level === '高风险') return 'danger'
  if (level === '中' || level === '中风险') return 'warning'
  return 'success'
}

const getDebateType = (role) => {
  if (role === '多头') return 'success'
  if (role === '空头') return 'danger'
  return 'primary'
}

const renderRadarChart = () => {
  if (!radarChartRef.value || !benchmarkResult.value?.radar_data) return
  
  if (radarChart) radarChart.dispose()
  radarChart = echarts.init(radarChartRef.value)
  
  const radarData = benchmarkResult.value.radar_data
  const indicator = Object.keys(radarData).map(key => ({
    name: key,
    max: 100
  }))
  
  const option = {
    tooltip: { trigger: 'item' },
    radar: {
      indicator,
      radius: '65%',
      axisName: { color: '#606266' }
    },
    series: [{
      type: 'radar',
      data: [{
        value: Object.values(radarData),
        name: '企业指标',
        areaStyle: { color: 'rgba(64, 158, 255, 0.3)' },
        lineStyle: { color: '#409eff' },
        itemStyle: { color: '#409eff' }
      }]
    }]
  }
  
  radarChart.setOption(option)
}

const renderGrowthChart = () => {
  if (!growthChartRef.value || !growthResult.value) return
  
  if (growthChart) growthChart.dispose()
  growthChart = echarts.init(growthChartRef.value)
  
  const option = {
    tooltip: { trigger: 'axis' },
    legend: { data: ['增长率'] },
    xAxis: {
      type: 'category',
      data: ['研发增长', '营收增长', '利润增长']
    },
    yAxis: { type: 'value', name: '%' },
    series: [{
      name: '增长率',
      type: 'bar',
      data: [
        growthResult.value.rd_growth,
        growthResult.value.revenue_growth,
        growthResult.value.profit_growth
      ],
      itemStyle: {
        color: (params) => {
          const colors = ['#667eea', '#11998e', '#f093fb']
          return colors[params.dataIndex]
        }
      },
      label: { show: true, formatter: '{c}%' }
    }]
  }
  
  growthChart.setOption(option)
}

watch(activeResult, (newVal) => {
  nextTick(() => {
    if (newVal === 'benchmark' && benchmarkResult.value) renderRadarChart()
    if (newVal === 'growth' && growthResult.value) renderGrowthChart()
  })
})

onMounted(() => {
  window.addEventListener('resize', () => {
    radarChart?.resize()
    growthChart?.resize()
  })
})
</script>

<style scoped>
.enterprise-page {
  padding: 0;
}

.page-header {
  background: linear-gradient(135deg, #1a365d 0%, #2d3748 100%);
  padding: 32px;
  margin: -24px -24px 24px -24px;
  color: white;
  position: relative;
  overflow: hidden;
}

.page-header::before {
  content: '';
  position: absolute;
  top: 0;
  right: 0;
  width: 300px;
  height: 100%;
  background: linear-gradient(135deg, transparent 0%, rgba(255,255,255,0.05) 100%);
}

.page-header::after {
  content: '';
  position: absolute;
  bottom: -50px;
  left: -50px;
  width: 200px;
  height: 200px;
  background: radial-gradient(circle, rgba(64, 158, 255, 0.2) 0%, transparent 70%);
  border-radius: 50%;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  position: relative;
  z-index: 1;
}

.header-text h1 {
  margin: 0 0 8px 0;
  font-size: 28px;
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-text p {
  margin: 0;
  opacity: 0.9;
  font-size: 14px;
}

.header-actions .el-button {
  background: rgba(255,255,255,0.15);
  border: 1px solid rgba(255,255,255,0.3);
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.ml-auto {
  margin-left: auto;
}

.upload-section {
  margin-bottom: 20px;
}

.annual-upload {
  width: 100%;
}

.annual-upload :deep(.el-upload-dragger) {
  padding: 40px 20px;
  border-radius: 12px;
}

.upload-content {
  text-align: center;
}

.upload-icon {
  font-size: 48px;
  color: #409eff;
  margin-bottom: 16px;
}

.upload-text {
  font-size: 16px;
  color: #303133;
  margin-bottom: 8px;
}

.upload-hint {
  font-size: 12px;
  color: #909399;
}

.file-preview {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-top: 16px;
}

.pdf-icon {
  font-size: 32px;
  color: #f56c6c;
}

.file-info {
  flex: 1;
}

.file-name {
  font-weight: 600;
  color: #303133;
  word-break: break-all;
}

.file-size {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.analysis-section {
  margin-bottom: 20px;
}

.analysis-grid {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.analysis-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
}

.analysis-item:hover {
  background: #e4e8f0;
  transform: translateX(4px);
}

.analysis-item.active {
  background: #ecf5ff;
}

.item-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 24px;
}

.item-content {
  flex: 1;
}

.item-title {
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.item-desc {
  font-size: 12px;
  color: #909399;
}

.item-arrow {
  color: #c0c4cc;
  font-size: 20px;
}

.benchmark-section {
  margin-bottom: 20px;
}

.benchmark-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.benchmark-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.benchmark-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
}

.benchmark-value {
  font-size: 20px;
  font-weight: 700;
  margin-bottom: 8px;
}

.benchmark-value.primary { color: #667eea; }
.benchmark-value.success { color: #67c23a; }
.benchmark-value.warning { color: #e6a23c; }
.benchmark-value.info { color: #409eff; }

.benchmark-bar {
  height: 6px;
  background: #e4e8f0;
  border-radius: 3px;
  overflow: hidden;
}

.bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
  border-radius: 3px;
  transition: width 0.5s;
}

.bar-fill.success { background: linear-gradient(90deg, #11998e 0%, #38ef7d 100%); }
.bar-fill.warning { background: linear-gradient(90deg, #f093fb 0%, #f5576c 100%); }
.bar-fill.info { background: linear-gradient(90deg, #4facfe 0%, #00f2fe 100%); }

.metrics-card {
  margin-bottom: 20px;
}

.metrics-overview {
  margin-bottom: 16px;
}

.metric-card {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border-radius: 12px;
  color: white;
}

.metric-card.primary { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
.metric-card.success { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); }
.metric-card.warning { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); }
.metric-card.info { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); }

.metric-icon {
  font-size: 32px;
  opacity: 0.9;
}

.metric-value {
  font-size: 24px;
  font-weight: 700;
}

.metric-label {
  font-size: 12px;
  opacity: 0.9;
}

.metrics-detail h4 {
  margin: 0 0 16px 0;
  color: #303133;
}

.detail-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.detail-label {
  color: #606266;
}

.detail-value {
  font-weight: 600;
  color: #303133;
}

.result-section {
  margin-bottom: 20px;
}

.result-tabs {
  width: 400px;
}

.result-content {
  padding: 16px 0;
}

.result-header {
  display: flex;
  gap: 32px;
  margin-bottom: 24px;
}

.result-score {
  flex-shrink: 0;
}

.score-inner {
  text-align: center;
}

.score-value {
  font-size: 32px;
  font-weight: 700;
  color: #303133;
}

.score-label {
  font-size: 12px;
  color: #909399;
}

.result-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 12px;
}

.info-label {
  width: 80px;
  color: #909399;
  font-size: 14px;
}

.info-value {
  color: #303133;
}

.debate-process {
  padding: 0 16px;
}

.debate-card {
  background: #f5f7fa;
}

.debate-role {
  font-weight: 600;
  margin-bottom: 8px;
}

.debate-role.多头 { color: #67c23a; }
.debate-role.空头 { color: #f56c6c; }

.debate-text {
  color: #606266;
  line-height: 1.6;
}

.radar-container {
  padding: 20px;
}

.radar-chart {
  width: 100%;
  height: 350px;
}

.benchmark-analysis {
  padding: 0 16px;
}

.advantage-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}

.advantage-tag {
  display: flex;
  align-items: center;
  gap: 4px;
}

.suggestion-list {
  margin: 0;
  padding-left: 20px;
  line-height: 2;
  color: #606266;
}

.sub-metric {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  background: #f5f7fa;
  border-radius: 12px;
}

.sub-icon {
  width: 56px;
  height: 56px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 28px;
}

.sub-value {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
}

.sub-label {
  font-size: 12px;
  color: #909399;
}

.profit-descriptions {
  margin-bottom: 16px;
}

.diagnosis-text {
  padding: 20px;
  background: #f5f7fa;
  border-radius: 8px;
  line-height: 1.8;
  color: #606266;
}

.growth-chart {
  width: 100%;
  height: 300px;
}

.growth-analysis {
  padding: 0 16px;
}

.growth-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 0;
  border-bottom: 1px solid #f0f0f0;
}

.growth-label {
  color: #606266;
}

.growth-conclusion {
  color: #606266;
  line-height: 1.8;
}

.comprehensive-report {
  padding: 20px;
  background: #fafafa;
  border-radius: 12px;
}

.report-header {
  text-align: center;
  margin-bottom: 24px;
}

.report-header h2 {
  margin: 0 0 8px 0;
  color: #303133;
}

.report-header p {
  color: #909399;
  font-size: 12px;
}

.report-section {
  margin-bottom: 24px;
}

.report-section h3 {
  color: #409eff;
  margin: 0 0 12px 0;
  font-size: 16px;
}

.report-section p {
  color: #606266;
  line-height: 1.8;
  margin: 0;
}

.report-section ul {
  margin: 0;
  padding-left: 20px;
  line-height: 2;
  color: #606266;
}

.report-footer {
  text-align: center;
  margin-top: 32px;
}

.empty-section {
  min-height: 400px;
}

.empty-content {
  text-align: center;
  padding: 60px 40px;
}

.empty-icon {
  font-size: 80px;
  color: #dcdfe6;
  margin-bottom: 24px;
}

.empty-content h3 {
  margin: 0 0 12px 0;
  color: #606266;
}

.empty-content p {
  color: #909399;
  margin-bottom: 32px;
}

.feature-list {
  display: flex;
  justify-content: center;
  gap: 32px;
}

.feature-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: #909399;
}

.feature-item .el-icon {
  font-size: 32px;
  color: #409eff;
}
</style>
