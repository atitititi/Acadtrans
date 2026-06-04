<template>
  <el-config-provider>
    <div class="app-wrapper">
      <!-- Header -->
      <header class="app-header">
        <div class="header-inner">
          <router-link to="/" class="logo">
            <el-icon class="logo-icon"><Document /></el-icon>
            <span class="logo-text">AcadTrans</span>
            <span class="logo-sub">学术翻译</span>
          </router-link>
          <nav class="nav-links">
            <router-link to="/" class="nav-link">
              <el-icon><Upload /></el-icon> 上传翻译
            </router-link>
            <router-link to="/tasks" class="nav-link">
              <el-icon><List /></el-icon> 任务列表
            </router-link>
          </nav>
        </div>
      </header>

      <!-- Main -->
      <main class="app-main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>

      <!-- Footer -->
      <footer class="app-footer">
        <span>AcadTrans · 学术 PDF 英译中系统 · Powered by PaddleOCR + Qwen2.5</span>
      </footer>
    </div>
  </el-config-provider>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useTaskStore } from '@/stores/taskStore'

const taskStore = useTaskStore()
onMounted(() => {
  taskStore.fetchTasks()
  taskStore.resumePolling()
})
</script>

<style>
* { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: 'Noto Sans SC', 'PingFang SC', 'Helvetica Neue', Arial, sans-serif;
  background: #f0f4f8;
  color: #1a2332;
  min-height: 100vh;
}

.app-wrapper {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

.app-header {
  background: linear-gradient(135deg, #1a2f4e 0%, #0f4c81 100%);
  color: white;
  box-shadow: 0 2px 12px rgba(0,0,0,0.15);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-inner {
  max-width: 1200px;
  margin: 0 auto;
  padding: 0 24px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  text-decoration: none;
  color: white;
}

.logo-icon { font-size: 24px; color: #64b5f6; }

.logo-text {
  font-size: 22px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.logo-sub {
  font-size: 13px;
  opacity: 0.65;
  border-left: 1px solid rgba(255,255,255,0.3);
  padding-left: 10px;
  margin-left: 4px;
}

.nav-links { display: flex; gap: 8px; }

.nav-link {
  display: flex;
  align-items: center;
  gap: 6px;
  color: rgba(255,255,255,0.85);
  text-decoration: none;
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 14px;
  transition: all 0.2s;
}

.nav-link:hover,
.nav-link.router-link-active {
  background: rgba(255,255,255,0.15);
  color: white;
}

.app-main {
  flex: 1;
  max-width: 1200px;
  width: 100%;
  margin: 0 auto;
  padding: 32px 24px;
}

.app-footer {
  text-align: center;
  padding: 16px;
  font-size: 12px;
  color: #8896a7;
  border-top: 1px solid #dde4ee;
  background: white;
}

.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
