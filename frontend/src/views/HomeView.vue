<template>
  <div class="home-view">
    <!-- Hero -->
    <div class="hero">
      <h1 class="hero-title">学术 PDF 英译中</h1>
      <p class="hero-desc">
        基于 PaddleOCR · PP-DocLayoutV2 · Qwen2.5<br />
        精准识别学术文献，专业翻译输出 Markdown
      </p>
    </div>

    <!-- Upload Card -->
    <el-card class="upload-card" shadow="never">
      <template #header>
        <div class="card-header">
          <el-icon><Upload /></el-icon>
          <span>上传 PDF 文件</span>
        </div>
      </template>

      <el-upload
        class="upload-dragger"
        drag
        :before-upload="handleBeforeUpload"
        :show-file-list="false"
        accept=".pdf"
      >
        <div class="upload-area">
          <el-icon class="upload-icon"><DocumentAdd /></el-icon>
          <div class="upload-text">
            <p class="primary-text">拖拽 PDF 文件到此处，或 <em>点击选择</em></p>
            <p class="secondary-text">仅支持 PDF 格式，最大 {{ maxSizeMB }}MB</p>
          </div>
        </div>
      </el-upload>

      <!-- Service Status -->
      <div class="service-status">
        <span class="status-label">服务状态：</span>
        <el-tag
          v-for="(info, name) in serviceStatus"
          :key="name"
          :type="info.status === 'ok' ? 'success' : 'danger'"
          size="small"
          style="margin-right: 8px"
        >
          {{ serviceLabels[name as keyof typeof serviceLabels] || name }}
          {{ info.status === 'ok' ? '✓' : '✗' }}
        </el-tag>
        <el-button
          link
          size="small"
          @click="checkServices"
          :loading="checkingServices"
        >
          刷新
        </el-button>
      </div>
    </el-card>

    <!-- Recent Tasks Preview -->
    <div v-if="recentTasks.length > 0" class="active-tasks">
      <h3 class="section-title">
        <el-icon><Loading /></el-icon> 最近任务
      </h3>
      <TaskCard
        v-for="task in recentTasks"
        :key="task.id"
        :task="task"
        compact
        @download="taskStore.downloadTask($event)"
      />
      <el-button
        v-if="taskStore.total > recentTasks.length"
        text
        type="primary"
        @click="$router.push('/tasks')"
      >
        查看全部 {{ taskStore.total }} 个任务 →
      </el-button>
    </div>

    <!-- Info Cards -->
    
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useTaskStore } from '@/stores/taskStore'
import { taskApi } from '@/api/tasks'
import TaskCard from '@/components/TaskCard.vue'

const taskStore = useTaskStore()
const maxSizeMB = 50
const checkingServices = ref(false)
const serviceStatus = ref<Record<string, { status: string }>>({})
const serviceLabels = {
  paddle_ocr: 'PaddleOCR',
  qwen: 'Qwen2.5'
}
const recentTasks = computed(() => taskStore.tasks.slice(0, 5))

async function handleBeforeUpload(file: File) {
  if (file.size > maxSizeMB * 1024 * 1024) {
    ElMessage.error(`文件过大，请上传 ${maxSizeMB}MB 以内的 PDF`)
    return false
  }

  try {
    await taskStore.uploadFile(file)
  } catch (e) {
    // error handled in store
  }
  return false // prevent default upload
}

async function checkServices() {
  checkingServices.value = true
  try {
    serviceStatus.value = await taskApi.checkServices() as Record<string, { status: string }>
  } catch {
    ElMessage.error('无法连接后端服务')
  } finally {
    checkingServices.value = false
  }
}

onMounted(() => {
  checkServices()
  taskStore.fetchTasks(1, 10)
  taskStore.resumePolling()
})
</script>

<style scoped>
.home-view { display: flex; flex-direction: column; gap: 24px; }

.hero {
  text-align: center;
  padding: 40px 0 20px;
}

.hero-title {
  font-size: 36px;
  font-weight: 800;
  background: linear-gradient(135deg, #1a2f4e, #0f4c81);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-bottom: 12px;
}

.hero-desc {
  font-size: 15px;
  color: #5a7194;
  line-height: 1.8;
}

.upload-card { border-radius: 12px; }

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
}

.upload-dragger :deep(.el-upload-dragger) {
  border: 2px dashed #c5d8ef;
  border-radius: 10px;
  background: #f8fbff;
  transition: all 0.3s;
  height: 160px;
}

.upload-dragger :deep(.el-upload-dragger:hover) {
  border-color: #3b82f6;
  background: #eff6ff;
}

.upload-area {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  gap: 12px;
}

.upload-icon { font-size: 40px; color: #93b8d8; }

.primary-text { font-size: 15px; color: #3b5a7a; }
.primary-text em { color: #2563eb; font-style: normal; }
.secondary-text { font-size: 12px; color: #8896a7; margin-top: 4px; }

.service-status {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 12px;
  font-size: 13px;
  color: #6b7a90;
}

.status-label { font-weight: 500; }

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #1a2332;
  margin-bottom: 12px;
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 16px;
}

.info-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  border: 1px solid #e2ecf5;
  transition: transform 0.2s, box-shadow 0.2s;
}

.info-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 20px rgba(0,0,0,0.08);
}

.info-icon { font-size: 28px; margin-bottom: 10px; }
.info-card h4 { font-size: 14px; font-weight: 600; margin-bottom: 6px; }
.info-card p { font-size: 13px; color: #6b7a90; line-height: 1.6; }
</style>
