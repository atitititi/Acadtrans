<template>
  <div class="task-detail-view" v-if="task">
    <div class="breadcrumb">
      <el-button link @click="$router.push('/tasks')">
        <el-icon><ArrowLeft /></el-icon> 返回列表
      </el-button>
    </div>

    <el-card class="detail-card" shadow="never">
      <template #header>
        <div class="detail-header">
          <div class="file-info">
            <el-icon class="file-icon"><Document /></el-icon>
            <div>
              <h2 class="filename">{{ task.filename }}</h2>
              <span class="task-id">ID: {{ task.id }}</span>
            </div>
          </div>
          <div class="header-actions">
            <el-button
              v-if="task.status === 'completed'"
              type="primary"
              :icon="Download"
              @click="taskStore.downloadTask(task.id)"
            >
              下载翻译结果
            </el-button>
            <el-popconfirm title="确认删除？" @confirm="handleDelete">
              <template #reference>
                <el-button type="danger" plain :icon="Delete">删除</el-button>
              </template>
            </el-popconfirm>
          </div>
        </div>
      </template>

      <!-- Status Banner -->
      <div class="status-banner" :class="`banner-${task.status}`">
        <el-icon class="banner-icon"><component :is="statusIcon" /></el-icon>
        <div>
          <div class="banner-title">{{ statusLabel }}</div>
          <div class="banner-sub" v-if="task.status === 'failed'">{{ task.error_message }}</div>
          <div class="banner-sub" v-else-if="task.completed_at">
            完成于 {{ formatTime(task.completed_at) }}
          </div>
        </div>
      </div>

      <!-- Progress Section -->
      <div v-if="isActive || task.status === 'completed'" class="progress-section">
        <div class="progress-header">
          <span>翻译进度</span>
          <span class="progress-pct">{{ Math.round(task.progress) }}%</span>
        </div>
        <el-progress
          :percentage="Math.round(task.progress)"
          :status="task.status === 'completed' ? 'success' : undefined"
          :stroke-width="10"
          :striped="isActive"
          :striped-flow="isActive"
          :duration="3"
        />
        <div class="progress-details">
          <div class="detail-stat">
            <span class="stat-val">{{ task.processed_pages }} / {{ task.total_pages }}</span>
            <span class="stat-key">页面</span>
          </div>
          <div class="detail-stat">
            <span class="stat-val">{{ task.processed_chunks }} / {{ task.total_chunks }}</span>
            <span class="stat-key">文本块</span>
          </div>
          <div class="detail-stat">
            <span class="stat-val">MD</span>
            <span class="stat-key">输出格式</span>
          </div>
        </div>
      </div>

      <!-- Metadata -->
      <el-descriptions :column="2" border style="margin-top: 20px">
        <el-descriptions-item label="文件名">{{ task.filename }}</el-descriptions-item>
        <el-descriptions-item label="输出格式">MD</el-descriptions-item>
        <el-descriptions-item label="总页数">{{ task.total_pages || '—' }}</el-descriptions-item>
        <el-descriptions-item label="分块数">{{ task.total_chunks || '—' }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatTime(task.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="完成时间">{{ formatTime(task.completed_at) || '—' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>

  <div v-else-if="loading" class="loading-state">
    <el-skeleton :rows="5" animated />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Download, Delete, ArrowLeft, Loading, CircleCheck, WarningFilled, Clock } from '@element-plus/icons-vue'
import { useTaskStore } from '@/stores/taskStore'
import { taskApi } from '@/api/tasks'
import type { TranslationTask } from '@/types/task'

const route = useRoute()
const router = useRouter()
const taskStore = useTaskStore()
const task = ref<TranslationTask | null>(null)
const loading = ref(true)
let pollInterval: ReturnType<typeof setInterval> | null = null

const isActive = computed(() =>
  task.value ? ['pending', 'extracting', 'translating', 'generating'].includes(task.value.status) : false
)

const statusLabel: Record<string, string> = {
  pending: '等待处理…',
  extracting: 'OCR 识别中…',
  translating: '翻译中…',
  generating: '生成输出文件…',
  completed: '翻译完成',
  failed: '翻译失败'
}

const statusIcon = computed(() => {
  switch (task.value?.status) {
    case 'completed': return CircleCheck
    case 'failed': return WarningFilled
    case 'pending': return Clock
    default: return Loading
  }
})

function formatTime(t?: string) {
  if (!t) return ''
  return new Date(t).toLocaleString('zh-CN')
}

async function loadTask() {
  const id = route.params.id as string
  try {
    task.value = await taskApi.getTask(id)
  } finally {
    loading.value = false
  }
}

async function pollProgress() {
  if (!task.value || !isActive.value) return
  const p = await taskApi.getProgress(task.value.id)
  if (task.value) {
    task.value.status = p.status
    task.value.progress = p.progress
    task.value.processed_pages = p.processed_pages
    task.value.total_pages = p.total_pages
    task.value.processed_chunks = p.processed_chunks
    task.value.total_chunks = p.total_chunks
    task.value.error_message = p.error_message
  }
  if (p.status === 'completed' || p.status === 'failed') {
    if (pollInterval) clearInterval(pollInterval)
    await loadTask() // refresh full data
  }
}

async function handleDelete() {
  if (task.value) {
    await taskStore.deleteTask(task.value.id)
    router.push('/tasks')
  }
}

onMounted(async () => {
  await loadTask()
  if (isActive.value) {
    pollInterval = setInterval(pollProgress, 2000)
  }
})

onUnmounted(() => {
  if (pollInterval) clearInterval(pollInterval)
})
</script>

<style scoped>
.task-detail-view { display: flex; flex-direction: column; gap: 20px; }

.breadcrumb { margin-bottom: -8px; }

.detail-card { border-radius: 12px; }

.detail-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.file-info { display: flex; align-items: center; gap: 12px; }
.file-icon { font-size: 28px; color: #3b82f6; }
.filename { font-size: 18px; font-weight: 600; margin-bottom: 4px; }
.task-id { font-size: 11px; color: #8896a7; font-family: monospace; }

.header-actions { display: flex; gap: 10px; }

.status-banner {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border-radius: 10px;
  margin-bottom: 20px;
}

.banner-pending { background: #f0f9ff; color: #0369a1; }
.banner-extracting, .banner-translating, .banner-generating { background: #fffbeb; color: #b45309; }
.banner-completed { background: #f0fdf4; color: #15803d; }
.banner-failed { background: #fef2f2; color: #b91c1c; }

.banner-icon { font-size: 22px; flex-shrink: 0; }
.banner-title { font-weight: 600; font-size: 15px; }
.banner-sub { font-size: 13px; opacity: 0.8; margin-top: 2px; }

.progress-section {
  background: #f8fafc;
  border-radius: 10px;
  padding: 16px;
  margin-bottom: 20px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  font-size: 14px;
  font-weight: 500;
  margin-bottom: 10px;
  color: #3b5a7a;
}

.progress-pct { font-size: 20px; font-weight: 700; color: #2563eb; }

.progress-details {
  display: flex;
  gap: 32px;
  margin-top: 14px;
}

.detail-stat { text-align: center; }
.stat-val { font-size: 18px; font-weight: 700; color: #1a2332; display: block; }
.stat-key { font-size: 12px; color: #8896a7; }

.loading-state { padding: 40px; background: white; border-radius: 12px; }
</style>
