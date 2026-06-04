<template>
  <div class="task-list-view">
    <div class="page-header">
      <h2 class="page-title">
        <el-icon><List /></el-icon> 翻译任务列表
      </h2>
      <div class="header-actions">
        <el-select v-model="filterStatus" placeholder="全部状态" clearable size="small" style="width: 140px" @change="onFilter">
          <el-option label="等待中" value="pending" />
          <el-option label="OCR 识别" value="extracting" />
          <el-option label="翻译中" value="translating" />
          <el-option label="已完成" value="completed" />
          <el-option label="失败" value="failed" />
        </el-select>
        <el-button :icon="Refresh" circle size="small" @click="refresh" :loading="taskStore.loading" />
        <el-button type="primary" size="small" @click="$router.push('/')">
          <el-icon><Plus /></el-icon> 新建翻译
        </el-button>
      </div>
    </div>

    <!-- Stats -->
    <div class="stats-row">
      <div class="stat-chip" v-for="s in statChips" :key="s.label">
        <span class="stat-num" :style="{ color: s.color }">{{ s.value }}</span>
        <span class="stat-label">{{ s.label }}</span>
      </div>
    </div>

    <!-- Task List -->
    <div v-if="taskStore.loading && taskStore.tasks.length === 0" class="loading-state">
      <el-skeleton :rows="3" animated />
    </div>

    <div v-else-if="taskStore.tasks.length === 0" class="empty-state">
      <el-empty description="暂无翻译任务">
        <el-button type="primary" @click="$router.push('/')">上传 PDF 开始翻译</el-button>
      </el-empty>
    </div>

    <div v-else>
      <TaskCard
        v-for="task in taskStore.tasks"
        :key="task.id"
        :task="task"
        @download="taskStore.downloadTask($event)"
        @delete="taskStore.deleteTask($event)"
      />
    </div>

    <!-- Pagination -->
    <div v-if="taskStore.total > pageSize" class="pagination">
      <el-pagination
        v-model:current-page="currentPage"
        :page-size="pageSize"
        :total="taskStore.total"
        layout="prev, pager, next, total"
        @current-change="onPageChange"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { Refresh, Plus } from '@element-plus/icons-vue'
import { useTaskStore } from '@/stores/taskStore'
import TaskCard from '@/components/TaskCard.vue'

const taskStore = useTaskStore()
const currentPage = ref(1)
const pageSize = 10
const filterStatus = ref('')

const statChips = computed(() => {
  const counts = taskStore.statusCounts
  const active =
    (counts.pending || 0) +
    (counts.extracting || 0) +
    (counts.translating || 0) +
    (counts.generating || 0)
  const all =
    active +
    (counts.completed || 0) +
    (counts.failed || 0)

  return [
    { label: '全部', value: all, color: '#3b82f6' },
    { label: '进行中', value: active, color: '#f59e0b' },
    { label: '已完成', value: counts.completed || 0, color: '#10b981' },
    { label: '失败', value: counts.failed || 0, color: '#ef4444' }
  ]
})

async function refresh() {
  await taskStore.fetchTasks(currentPage.value, pageSize, filterStatus.value || undefined)
}

async function onPageChange(page: number) {
  currentPage.value = page
  await taskStore.fetchTasks(page, pageSize, filterStatus.value || undefined)
}

async function onFilter() {
  currentPage.value = 1
  await taskStore.fetchTasks(1, pageSize, filterStatus.value || undefined)
}

onMounted(() => refresh())
</script>

<style scoped>
.task-list-view { display: flex; flex-direction: column; gap: 20px; }

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.page-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: 700;
  color: #1a2332;
}

.header-actions { display: flex; align-items: center; gap: 10px; }

.stats-row {
  display: flex;
  gap: 16px;
  background: white;
  border: 1px solid #e2ecf5;
  border-radius: 10px;
  padding: 16px 24px;
}

.stat-chip { text-align: center; }

.stat-num { font-size: 24px; font-weight: 700; display: block; }
.stat-label { font-size: 12px; color: #8896a7; }

.loading-state, .empty-state {
  background: white;
  border-radius: 10px;
  padding: 40px;
  border: 1px solid #e2ecf5;
}

.pagination { display: flex; justify-content: center; }
</style>
