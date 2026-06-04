<template>
  <div class="task-card" :class="{ compact }">
    <div class="task-header">
      <div class="task-info">
        <el-icon class="file-icon"><Document /></el-icon>
        <div>
          <div class="filename">{{ task.filename }}</div>
          <div class="meta">
            <el-tag size="small" type="info" effect="plain">
              MD
            </el-tag>
            <span class="time">{{ formatTime(task.created_at) }}</span>
          </div>
        </div>
      </div>
      <div class="task-actions">
        <el-button
          v-if="task.status === 'completed'"
          type="primary"
          size="small"
          :icon="Download"
          @click="emit('download', task.id)"
        >
          下载
        </el-button>
        <el-button
          v-if="!compact"
          size="small"
          :icon="View"
          @click="$router.push(`/tasks/${task.id}`)"
        />
        <el-popconfirm
          v-if="!compact"
          title="确认删除此任务？"
          @confirm="emit('delete', task.id)"
        >
          <template #reference>
            <el-button size="small" :icon="Delete" type="danger" plain />
          </template>
        </el-popconfirm>
      </div>
    </div>

    <!-- Status & Progress -->
    <div class="task-status-row">
      <el-tag :type="statusType" size="small" effect="dark">
        {{ statusLabel }}
      </el-tag>
      <span v-if="isActive" class="progress-text">
        {{ task.processed_pages }}/{{ task.total_pages }} 页
        <template v-if="task.total_chunks > 0">
          · {{ task.processed_chunks }}/{{ task.total_chunks }} 块
        </template>
      </span>
      <span v-if="task.status === 'failed'" class="error-text">
        {{ task.error_message }}
      </span>
    </div>

    <el-progress
      v-if="isActive || task.status === 'completed'"
      :percentage="Math.round(task.progress)"
      :status="task.status === 'completed' ? 'success' : undefined"
      :stroke-width="6"
      :striped="isActive"
      :striped-flow="isActive"
      :duration="3"
      style="margin-top: 8px"
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Download, Delete, View } from '@element-plus/icons-vue'
import type { TranslationTask } from '@/types/task'
import { useTaskStore } from '@/stores/taskStore'

const props = defineProps<{
  task: TranslationTask
  compact?: boolean
}>()

const emit = defineEmits<{
  download: [id: string]
  delete: [id: string]
}>()

const taskStore = useTaskStore()

const isActive = computed(() =>
  ['pending', 'extracting', 'translating', 'generating'].includes(props.task.status)
)

const statusMap: Record<string, { label: string; type: string }> = {
  pending: { label: '等待中', type: 'info' },
  extracting: { label: 'OCR 识别', type: 'warning' },
  translating: { label: '翻译中', type: 'primary' },
  generating: { label: '生成文件', type: 'warning' },
  completed: { label: '已完成', type: 'success' },
  failed: { label: '失败', type: 'danger' }
}

const statusLabel = computed(() => statusMap[props.task.status]?.label || props.task.status)
const statusType = computed(() => statusMap[props.task.status]?.type as any || 'info')

function formatTime(t?: string) {
  if (!t) return ''
  return new Date(t).toLocaleString('zh-CN', {
    month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit'
  })
}

// Wire download/delete to store if not handled by parent
function handleDownload(id: string) {
  taskStore.downloadTask(id)
}
</script>

<style scoped>
.task-card {
  background: white;
  border: 1px solid #e2ecf5;
  border-radius: 10px;
  padding: 16px;
  margin-bottom: 10px;
  transition: box-shadow 0.2s;
}

.task-card:hover { box-shadow: 0 2px 12px rgba(0,0,0,0.06); }

.task-card.compact { padding: 12px; }

.task-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}

.task-info { display: flex; align-items: flex-start; gap: 10px; flex: 1; min-width: 0; }

.file-icon { font-size: 22px; color: #3b82f6; flex-shrink: 0; margin-top: 2px; }

.filename {
  font-size: 14px;
  font-weight: 500;
  color: #1a2332;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 400px;
}

.meta { display: flex; align-items: center; gap: 8px; margin-top: 4px; }
.time { font-size: 12px; color: #8896a7; }

.task-actions { display: flex; gap: 6px; flex-shrink: 0; }

.task-status-row {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
}

.progress-text { font-size: 12px; color: #5a7194; }
.error-text { font-size: 12px; color: #ef4444; }
</style>
