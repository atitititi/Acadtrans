import api from './index'
import type { TranslationTask, TaskListResponse, TaskProgress } from '@/types/task'

export const taskApi = {
  async uploadPdf(file: File): Promise<TranslationTask> {
    const formData = new FormData()
    formData.append('file', file)
    const res = await api.post<TranslationTask>(
      '/tasks/upload',
      formData,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    )
    return res.data
  },

  async listTasks(page = 1, size = 10, status?: string): Promise<TaskListResponse> {
    const params: Record<string, unknown> = { page, size }
    if (status) params.status = status
    const res = await api.get<TaskListResponse>('/tasks/', { params })
    return res.data
  },

  async getTask(taskId: string): Promise<TranslationTask> {
    const res = await api.get<TranslationTask>(`/tasks/${taskId}`)
    return res.data
  },

  async getProgress(taskId: string): Promise<TaskProgress> {
    const res = await api.get<TaskProgress>(`/tasks/${taskId}/progress`)
    return res.data
  },

  getDownloadUrl(taskId: string): string {
    return `/api/v1/tasks/${taskId}/download`
  },

  async deleteTask(taskId: string): Promise<void> {
    await api.delete(`/tasks/${taskId}`)
  },

  async checkServices(): Promise<Record<string, unknown>> {
    const res = await api.get('/health/services')
    return res.data
  }
}
