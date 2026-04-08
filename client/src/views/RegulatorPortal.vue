<template>
  <div class="regulator-portal">
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>🔒 监管机构入口 - 主动巡查</span>
          <el-button type="primary" @click="startScan" :loading="scanning">
            🔍 一键扫描所有企业
          </el-button>
        </div>
      </template>
      
      <el-empty v-if="!flaggedCompanies.length && !scanning" description="点击上方按钮开始巡查" />
    </el-card>

    <el-card v-if="flaggedCompanies.length" style="margin-top: 20px;">
      <template #header>
        <span>📊 高风险企业排行榜 (共 {{ flaggedCompanies.length }} 家)</span>
      </template>
      
      <el-table :data="flaggedCompanies" stripe style="width: 100%">
        <el-table-column type="index" width="60" label="#" />
        <el-table-column prop="metrics.company_name" label="企业名称" width="180" />
        <el-table-column label="触发规则" min-width="300">
          <template #default="{ row }">
            <el-tag v-for="risk in row.risks" :key="risk.name" 
              :type="risk.level >= 3 ? 'danger' : 'warning'" 
              style="margin-right: 5px;" size="small">
              {{ risk.name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="风险评分" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getScoreType(row.risks)" size="small">
              {{ getScore(row.risks) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="center">
          <template #default="{ row, $index }">
            <el-button v-if="row.needsDebate" type="primary" size="small" @click="investigate(row, $index)">
              深度辩论
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card v-for="(inv, idx) in investigations" :key="idx" style="margin-top: 20px;">
      <template #header>
        <span>🤖 {{ inv.companyName }} - 辩论分析报告</span>
      </template>
      
      <el-row :gutter="20">
        <el-col :span="12">
          <el-card shadow="hover" body-style="background: #f0f9eb;">
            <template #header><span style="color: #67C23A;">🟢 多头观点</span></template>
            <p v-for="(msg, i) in inv.messages" :key="i">
              <template v-if="msg.role === '多头'">{{ msg.content }}</template>
            </p>
          </el-card>
        </el-col>
        <el-col :span="12">
          <el-card shadow="hover" body-style="background: #fef0f0;">
            <template #header><span style="color: #F56C6C;">🔴 空头观点</span></template>
            <p v-for="(msg, i) in inv.messages" :key="i">
              <template v-if="msg.role === '空头'">{{ msg.content }}</template>
            </p>
          </el-card>
        </el-col>
      </el-row>
      
      <el-divider />
      
      <el-row>
        <el-col :span="16">
          <h4>⚖️ 裁判结论</h4>
          <p>{{ inv.verdict }}</p>
          <p style="color: #909399; margin-top: 5px;">{{ inv.suggestion }}</p>
        </el-col>
        <el-col :span="8" style="text-align: center;">
          <h4>风险等级</h4>
          <el-tag :type="inv.riskLevel === '高' ? 'danger' : 'warning'" size="large">
            {{ inv.riskLevel }}风险
          </el-tag>
        </el-col>
      </el-row>
    </el-card>

    <el-card v-if="investigations.length" style="margin-top: 20px;">
      <template #header>📄 生成监管问询函</template>
      <el-button type="success" @click="generateLetter" :loading="generating">
        生成正式问询函
      </el-button>
      
      <div v-if="inquiryLetter">
        <el-divider />
        <el-input v-model="inquiryLetter" type="textarea" :rows="15" />
        <el-button type="primary" style="margin-top: 10px;" @click="downloadLetter">
          下载问询函
        </el-button>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { scanCompanies, investigateCompany, generateInquiryLetter } from '../api'

const scanning = ref(false)
const flaggedCompanies = ref([])
const investigations = ref([])
const inquiryLetter = ref('')
const generating = ref(false)

const getScore = (risks) => risks.reduce((sum, r) => sum + r.level, 0)
const getScoreType = (risks) => {
  const score = getScore(risks)
  if (score >= 4) return 'danger'
  if (score >= 2) return 'warning'
  return 'info'
}

const startScan = async () => {
  scanning.value = true
  try {
    const res = await scanCompanies()
    flaggedCompanies.value = res.data.data || []
  } catch (e) {
    ElMessage.error('扫描失败')
  } finally {
    scanning.value = false
  }
}

const investigate = async (company, index) => {
  try {
    const res = await investigateCompany(company.metrics)
    const result = res.data.data
    investigations.value.push(result)
  } catch (e) {
    ElMessage.error('调查失败')
  }
}

const generateLetter = async () => {
  if (investigations.value.length === 0) return
  generating.value = true
  try {
    const res = await generateInquiryLetter(investigations.value)
    inquiryLetter.value = res.data.data
  } catch (e) {
    ElMessage.error('生成失败')
  } finally {
    generating.value = false
  }
}

const downloadLetter = () => {
  const blob = new Blob([inquiryLetter.value], { type: 'text/plain' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = '监管问询函.txt'
  a.click()
  URL.revokeObjectURL(url)
}
</script>

<style scoped>
.regulator-portal { max-width: 1200px; }
</style>
