<template>
  <div class="company-portal">
    <el-card class="upload-card">
      <template #header>
        <span>📤 上传年报分析</span>
      </template>
      <el-upload
        drag
        :auto-upload="false"
        :limit="1"
        accept=".pdf"
        @change="handleFileChange"
      >
        <el-icon class="el-icon--upload"><upload-filled /></el-icon>
        <div class="el-upload__text">拖拽PDF文件或 <em>点击上传</em></div>
      </el-upload>
      
      <el-button v-if="file" type="primary" :loading="uploading" @click="uploadFile" style="margin-top: 15px; width: 100%;">
        解析并分析
      </el-button>
    </el-card>

    <el-row :gutter="20" v-if="metrics">
      <el-col :span="8">
        <el-card>
          <template #header>基准对比</template>
          <el-statistic title="行业平均研发增长率" :value="industryAvg.avg_rd_growth || 0" suffix="%" />
          <el-statistic title="行业平均营收增长率" :value="industryAvg.avg_revenue_growth || 0" suffix="%" style="margin-top: 10px;" />
          <el-statistic title="行业平均研发占营收比" :value="industryAvg.avg_rd_ratio || 0" suffix="%" style="margin-top: 10px;" />
        </el-card>
      </el-col>
      
      <el-col :span="16">
        <el-card>
          <template #header>提取的财务指标</template>
          <el-row :gutter="10">
            <el-col :span="8"><el-statistic title="营收" :value="metrics.revenue" suffix="亿元" /></el-col>
            <el-col :span="8"><el-statistic title="净利润" :value="metrics.net_profit" suffix="亿元" /></el-col>
            <el-col :span="8"><el-statistic title="研发费用" :value="metrics.rd_expense" suffix="亿元" /></el-col>
          </el-row>
          <el-row :gutter="10" style="margin-top: 15px;">
            <el-col :span="6"><el-statistic title="研发增长" :value="metrics.rd_growth_rate" suffix="%" :value-style="{color: metrics.rd_growth_rate > 30 ? '#E6A23C' : '#67C23A'}" /></el-col>
            <el-col :span="6"><el-statistic title="营收增长" :value="metrics.revenue_growth_rate" suffix="%" /></el-col>
            <el-col :span="6"><el-statistic title="研发占营收比" :value="metrics.rd_to_revenue_ratio" suffix="%" /></el-col>
            <el-col :span="6"><el-statistic title="利润率" :value="metrics.profit_margin" suffix="%" /></el-col>
          </el-row>
          
          <el-alert v-if="rdGap > 20" type="warning" :closable="false" style="margin-top: 15px;">
            ⚠️ 研发投入增速超出营收增速 {{ rdGap.toFixed(1) }} 个百分点，触发辩论分析
          </el-alert>
          <el-alert v-else type="success" :closable="false" style="margin-top: 15px;">
            ✅ 研发效率处于正常范围
          </el-alert>
        </el-card>
      </el-col>
    </el-row>

    <el-card v-if="metrics" style="margin-top: 20px;">
      <template #header>
        <span>🤖 辩论式智能体诊断</span>
      </template>
      <el-button type="primary" :loading="debating" @click="startDebate">
        启动研发浪费检测辩论
      </el-button>

      <div v-if="debateResult" style="margin-top: 20px;">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-card shadow="hover" body-style="background: #f0f9eb;">
              <template #header><span style="color: #67C23A;">🟢 多头观点</span></template>
              <p v-for="(msg, i) in debateResult.messages" :key="i">
                <template v-if="msg.role === '多头'">{{ msg.content }}</template>
              </p>
            </el-card>
          </el-col>
          <el-col :span="12">
            <el-card shadow="hover" body-style="background: #fef0f0;">
              <template #header><span style="color: #F56C6C;">🔴 空头观点</span></template>
              <p v-for="(msg, i) in debateResult.messages" :key="i">
                <template v-if="msg.role === '空头'">{{ msg.content }}</template>
              </p>
            </el-card>
          </el-col>
        </el-row>

        <el-divider />

        <el-row :gutter="20">
          <el-col :span="16">
            <h4>⚖️ 最终裁决</h4>
            <p>{{ debateResult.verdict }}</p>
            <p style="margin-top: 10px; color: #909399;">建议：{{ debateResult.suggestion }}</p>
          </el-col>
          <el-col :span="8">
            <h4>风险等级</h4>
            <el-tag :type="debateResult.riskLevel === '高' ? 'danger' : debateResult.riskLevel === '中' ? 'warning' : 'success'" size="large">
              {{ debateResult.riskLevel }}风险
            </el-tag>
          </el-col>
        </el-row>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { UploadFilled } from '@element-plus/icons-vue'
import { getIndustryAvg, uploadPDF, runDebate } from '../api'

const file = ref(null)
const uploading = ref(false)
const debating = ref(false)
const metrics = ref(null)
const debateResult = ref(null)
const industryAvg = ref({})

const rdGap = computed(() => {
  if (!metrics.value) return 0
  return (metrics.value.rd_growth_rate || 0) - (metrics.value.revenue_growth_rate || 0)
})

onMounted(async () => {
  try {
    const res = await getIndustryAvg()
    industryAvg.value = res.data.data || {}
  } catch (e) {
    console.error(e)
  }
})

const handleFileChange = (uploadFile) => {
  file.value = uploadFile.raw
}

const uploadFile = async () => {
  if (!file.value) return
  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', file.value)
    formData.append('companyName', '临时上传企业')
    
    const res = await uploadPDF(formData)
    metrics.value = res.data.data
    debateResult.value = null
  } catch (e) {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const startDebate = async () => {
  if (!metrics.value) return
  debating.value = true
  try {
    const res = await runDebate('临时上传企业', metrics.value)
    debateResult.value = res.data.data
  } catch (e) {
    ElMessage.error('辩论分析失败')
  } finally {
    debating.value = false
  }
}
</script>

<style scoped>
.company-portal { max-width: 1200px; }
.upload-card { margin-bottom: 20px; }
</style>
