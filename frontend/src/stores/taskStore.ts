import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { taskApi } from '@/api/tasks'
import type { TranslationTask, TaskProgress } from '@/types/task'
import { ElMessage } from 'element-plus'

export const useTaskStore = defineStore('tasks', () => {
  const tasks = ref<TranslationTask[]>([])
  const total = ref(0)
  const statusCounts = ref<Record<string, number>>({
    pending: 0,
    extracting: 0,
    translating: 0,
    generating: 0,
    completed: 0,
    failed: 0
  })
  const currentTask = ref<TranslationTask | null>(null)
  const loading = ref(false)
  const pollingMap = ref<Map<string, ReturnType<typeof setInterval>>>(new Map())

  const activeTasks = computed(() =>
    tasks.value.filter(t =>
      ['pending', 'extracting', 'translating', 'generating'].includes(t.status)
    )
  )

  async function fetchTasks(page = 1, size = 10, status?: string) {
    loading.value = true
    try {
      const res = await taskApi.listTasks(page, size, status)
      tasks.value = res.tasks
      total.value = res.total
      statusCounts.value = res.status_counts
    } finally {
      loading.value = false
    }
  }

  async function uploadFile(file: File): Promise<TranslationTask> {
    const task = await taskApi.uploadPdf(file)
    tasks.value.unshift(task)
    total.value++
    startPolling(task.id)
    ElMessage.success(`任务已创建：${file.name}`)
    return task
  }

  function startPolling(taskId: string) {
    if (pollingMap.value.has(taskId)) return

    const interval = setInterval(async () => {
      try {
        const progress = await taskApi.getProgress(taskId)
        updateTaskProgress(taskId, progress)

        if (progress.status === 'completed' || progress.status === 'failed') {
          stopPolling(taskId)
          if (progress.status === 'completed') {
            ElMessage.success(`翻译完成！`)
            // Refresh full task data
            const full = await taskApi.getTask(taskId)
            const idx = tasks.value.findIndex(t => t.id === taskId)
            if (idx !== -1) tasks.value[idx] = full
          } else {
            ElMessage.error(`翻译失败：${progress.error_message}`)
          }
        }
      } catch (e) {
        console.error('Polling error:', e)
      }
    }, 2000)

    pollingMap.value.set(taskId, interval)
  }

  function stopPolling(taskId: string) {
    const interval = pollingMap.value.get(taskId)
    if (interval) {
      clearInterval(interval)
      pollingMap.value.delete(taskId)
    }
  }

  function updateTaskProgress(taskId: string, progress: TaskProgress) {
    const task = tasks.value.find(t => t.id === taskId)
    if (task) {
      task.status = progress.status
      task.progress = progress.progress
      task.processed_pages = progress.processed_pages
      task.total_pages = progress.total_pages
      task.processed_chunks = progress.processed_chunks
      task.total_chunks = progress.total_chunks
      task.error_message = progress.error_message
    }
  }

  async function deleteTask(taskId: string) {
    await taskApi.deleteTask(taskId)
    tasks.value = tasks.value.filter(t => t.id !== taskId)
    total.value--
    stopPolling(taskId)
    ElMessage.success('任务已删除')
  }

  function downloadTask(taskId: string) {
    const url = taskApi.getDownloadUrl(taskId)
    const a = document.createElement('a')
    a.href = url
    a.click()
  }

  function resumePolling() {
    tasks.value
      .filter(t => ['pending', 'extracting', 'translating', 'generating'].includes(t.status))
      .forEach(t => startPolling(t.id))
  }

  return {
    tasks, total, statusCounts, currentTask, loading, activeTasks,
    fetchTasks, uploadFile, deleteTask, downloadTask,
    startPolling, stopPolling, resumePolling
  }
})
