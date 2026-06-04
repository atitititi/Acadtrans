export type TaskStatus =
  | 'pending'
  | 'extracting'
  | 'translating'
  | 'generating'
  | 'completed'
  | 'failed'

export interface TranslationTask {
  id: string
  filename: string
  output_format: 'md'
  status: TaskStatus
  total_pages: number
  processed_pages: number
  total_chunks: number
  processed_chunks: number
  progress: number
  error_message?: string
  output_path?: string
  created_at?: string
  updated_at?: string
  completed_at?: string
}

export interface TaskProgress {
  id: string
  status: TaskStatus
  progress: number
  processed_pages: number
  total_pages: number
  processed_chunks: number
  total_chunks: number
  error_message?: string
}

export interface TaskListResponse {
  tasks: TranslationTask[]
  total: number
  status_counts: Record<TaskStatus, number>
}
