<template>
  <div class="data-viewer">
    <el-row :gutter="20">
      <el-col :span="8">
        <el-card>
          <template #header>行业平均指标</template>
          <el-statistic title="平均营收" :value="industryAvg.avg_revenue || 0" suffix="亿元" />
          <el-statistic title="平均研发费用" :value="industryAvg.avg_rd || 0" suffix="亿元" style="margin-top: 10px;" />
          <el-statistic title="平均研发占营收比" :value="industryAvg.avg_rd_ratio || 0" suffix="%" style="margin-top: 10px;" />
          <el-statistic title="平均营收增长率" :value="industryAvg.avg_revenue_growth || 0" suffix="%" style="margin-top: 10px;" />
        </el-card>
      </el-col>
      <el-col :span="16">
        <el-card>
          <template #header>企业分布概览</template>
          <div ref="chartRef" style="height: 250px;"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-card style="margin-top: 20px;">
      <template #header>
        <span>已入库企业 ({{ metrics.length }} 家)</span>
        <el-button type="text" @click="loadData">刷新</el-button>
      </template>
      
      <el-table :data="metrics" stripe style="width: 100%" max-height="400">
        <el-table-column prop="company_name" label="公司名称" width="180" />
        <el-table-column prop="revenue" label="营收(亿)" width="100" sortable />
        <el-table-column prop="net_profit" label="净利润(亿)" width="100" sortable />
        <el-table-column prop="rd_expense" label="研发费用(亿)" width="110" sortable />
        <el-table-column prop="rd_growth_rate" label="研发增长(%)" width="110" sortable>
          <template #default="{ row }">
            <span :style="{ color: row.rd_growth_rate > 30 ? '#E6A23C' : '#67C23A' }">
              {{ row.rd_growth_rate }}%
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="revenue_growth_rate" label="营收增长(%)" width="110" sortable />
        <el-table-column prop="rd_to_revenue_ratio" label="研发占比(%)" width="110" sortable />
        <el-table-column prop="profit_margin" label="利润率(%)" width="100" sortable />
        <el-table-column prop="report_year" label="年份" width="80" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { getMetrics, getIndustryAvg } from '../api'

const metrics = ref([])
const industryAvg = ref({})
const chartRef = ref(null)
let chart = null

const loadData = async () => {
  try {
    const [metricsRes, avgRes] = await Promise.all([getMetrics(), getIndustryAvg()])
    metrics.value = metricsRes.data.data || []
    industryAvg.value = avgRes.data.data || {}
    await nextTick()
    renderChart()
  } catch (e) {
    console.error(e)
  }
}

const renderChart = () => {
  if (!chartRef.value) return
  if (chart) chart.dispose()
  
  chart = echarts.init(chartRef.value)
  
  const data = metrics.value.slice(0, 10).map(m => ({
    name: m.company_name.substring(0, 8),
    revenue: m.revenue,
    rd: m.rd_expense,
    rdRatio: m.rd_to_revenue_ratio
  }))
  
  chart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['营收', '研发费用'] },
    xAxis: { type: 'category', data: data.map(d => d.name), axisLabel: { rotate: 30 } },
    yAxis: [
      { type: 'value', name: '金额(亿)', position: 'left' },
      { type: 'value', name: '研发占比(%)', position: 'right', max: 50 }
    ],
    series: [
      { name: '营收', type: 'bar', data: data.map(d => d.revenue), itemStyle: { color: '#409EFF' } },
      { name: '研发费用', type: 'bar', data: data.map(d => d.rd), itemStyle: { color: '#67C23A' } },
      { name: '研发占比', type: 'line', yAxisIndex: 1, data: data.map(d => d.rdRatio), 
        itemStyle: { color: '#E6A23C' }, smooth: true }
    ]
  })
}

onMounted(loadData)
</script>

<style scoped>
.data-viewer { max-width: 1400px; }
</style>
