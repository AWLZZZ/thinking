<script setup>
import { ref, reactive, onMounted } from 'vue'
import axios from 'axios'
import { 
  LogIn, 
  LogOut, 
  Send, 
  RefreshCw, 
  History, 
  BrainCircuit,
  Loader2,
  CheckCircle2
} from 'lucide-vue-next'

// --- 配置 (优先从环境变量读取，否则自动根据当前域名生成) ---
const API_BASE = import.meta.env.VITE_API_BASE || `http://${window.location.hostname}:8005/api`

// --- 状态 ---
const user = reactive({
  isLoggedIn: false,
  email: '',
  progress: 0
})

const appState = reactive({
  loading: false,
  submitting: false,
  showHistory: false,
  question: '点击下方按钮，唤醒今日思考...',
  answer: '',
  feedback: '',
  history: []
})

const error = ref('')

// --- 方法 ---
const login = async () => {
  if (!user.email || !user.email.includes('@')) {
    error.value = '请输入有效的邮箱地址'
    return
  }
  appState.loading = true
  try {
    const res = await axios.post(`${API_BASE}/login`, { email: user.email })
    user.isLoggedIn = true
    user.progress = res.data.progress
    error.value = ''
  } catch (err) {
    error.value = '登录失败，请检查后端连接'
  } finally {
    appState.loading = false
  }
}

const logout = () => {
  user.isLoggedIn = false
  user.email = ''
  appState.question = '点击下方按钮，唤醒今日思考...'
  appState.answer = ''
  appState.feedback = ''
  appState.showHistory = false
}

const getQuestion = async () => {
  appState.loading = true
  try {
    const res = await axios.get(`${API_BASE}/question`)
    appState.question = res.data.question
    appState.feedback = ''
    appState.answer = ''
  } catch (err) {
    appState.question = '机器似乎在打瞌睡，请稍后再试。'
  } finally {
    appState.loading = false
  }
}

const submit = async () => {
  if (appState.answer.length < 5) {
    error.value = '思考太浅了，请至少输入 5 个字'
    return
  }
  appState.submitting = true
  error.value = ''
  try {
    const res = await axios.post(`${API_BASE}/submit`, {
      email: user.email,
      question: appState.question,
      answer: appState.answer,
      day: user.progress
    })
    appState.feedback = res.data.feedback
    user.progress = res.data.new_day
  } catch (err) {
    error.value = '提交失败，请重试'
  } finally {
    appState.submitting = false
  }
}

const toggleHistory = async () => {
  appState.showHistory = !appState.showHistory
  if (appState.showHistory) {
    try {
      const res = await axios.get(`${API_BASE}/history?email=${user.email}`)
      appState.history = res.data.history
    } catch (err) {
      console.error(err)
    }
  }
}
</script>

<template>
  <div class="min-h-screen bg-[#F8F9FA] text-[#1A1A1A] font-sans p-4 md:p-8 flex flex-col items-center justify-center">
    
    <!-- 登录视图 -->
    <div v-if="!user.isLoggedIn" class="w-full max-w-md bg-white rounded-[32px] p-10 shadow-2xl shadow-black/5 border border-gray-100 transition-all duration-500 animate-in fade-in zoom-in">
      <div class="flex flex-col items-center mb-8">
        <div class="w-16 h-16 bg-black rounded-2xl flex items-center justify-center mb-4 shadow-lg">
          <BrainCircuit class="text-white w-8 h-8" />
        </div>
        <h1 class="text-3xl font-bold tracking-tight">使用你的大脑</h1>
        <p class="text-gray-400 mt-2">极简主义者的每日思考实验</p>
      </div>

      <div class="space-y-6">
        <div>
          <label class="block text-sm font-medium text-gray-500 mb-2 ml-1">进入你的思考空间</label>
          <input 
            v-model="user.email"
            type="email" 
            placeholder="you@example.com"
            class="w-full px-5 py-4 bg-gray-50 border-transparent focus:border-black focus:bg-white focus:ring-4 focus:ring-black/5 rounded-2xl outline-none transition-all duration-300 placeholder:text-gray-300"
            @keyup.enter="login"
          />
        </div>

        <button 
          @click="login"
          :disabled="appState.loading"
          class="w-full bg-black text-white font-semibold py-4 rounded-2xl flex items-center justify-center gap-2 hover:bg-zinc-800 active:scale-[0.98] transition-all disabled:opacity-50 shadow-xl shadow-black/10"
        >
          <Loader2 v-if="appState.loading" class="animate-spin w-5 h-5" />
          <span v-else>🚀 开启我的 21 天之旅</span>
        </button>

        <p v-if="error" class="text-red-500 text-sm text-center font-medium">{{ error }}</p>
      </div>
    </div>

    <!-- 主界面 -->
    <div v-else class="w-full max-w-2xl bg-white rounded-[40px] p-8 md:p-12 shadow-2xl shadow-black/5 border border-gray-50 relative overflow-hidden transition-all duration-700 animate-in slide-in-from-bottom-8">
      
      <!-- 顶部状态栏 -->
      <div class="flex items-center justify-between mb-10">
        <div class="flex items-center gap-3">
          <div class="bg-accent/10 text-accent px-4 py-1.5 rounded-full text-sm font-bold flex items-center gap-2">
            <CheckCircle2 class="w-4 h-4" />
            打卡进度 {{ user.progress }}/21
          </div>
        </div>
        <button @click="logout" class="text-gray-400 hover:text-red-500 flex items-center gap-1.5 text-sm font-medium transition-colors">
          退出登录
          <LogOut class="w-4 h-4" />
        </button>
      </div>

      <!-- 问答区 -->
      <div class="space-y-8">
        <div class="min-h-[140px] flex flex-col justify-center">
          <h2 class="text-2xl md:text-3xl font-bold leading-tight mb-6">
            {{ appState.question }}
          </h2>
          <button 
            @click="getQuestion"
            :disabled="appState.loading"
            class="inline-flex items-center gap-2 text-gray-500 hover:text-black font-semibold transition-colors disabled:opacity-30"
          >
            <RefreshCw :class="['w-5 h-5', appState.loading ? 'animate-spin' : '']" />
            <span v-if="user.progress === 0">点此开始第一题</span>
            <span v-else>吐出一个新问题</span>
          </button>
        </div>

        <div class="relative">
          <textarea 
            v-model="appState.answer"
            placeholder="让思想在这里着陆..."
            class="w-full min-h-[180px] p-6 bg-gray-50 border-transparent focus:border-black focus:bg-white focus:ring-4 focus:ring-black/5 rounded-3xl outline-none transition-all duration-300 resize-none text-lg leading-relaxed shadow-inner"
          ></textarea>
          
          <button 
            @click="submit"
            :disabled="appState.submitting || !appState.answer"
            class="absolute bottom-4 right-4 bg-black text-white p-4 rounded-2xl hover:bg-zinc-800 disabled:opacity-20 active:scale-95 transition-all shadow-lg"
          >
            <Loader2 v-if="appState.submitting" class="animate-spin w-6 h-6" />
            <Send v-else class="w-6 h-6" />
          </button>
        </div>

        <!-- 反馈区 -->
        <div v-if="appState.feedback" class="pt-6 animate-in fade-in slide-in-from-top-4">
          <div class="bg-gray-50 rounded-3xl p-8 border border-gray-100 italic text-gray-700 leading-relaxed relative">
            <div class="absolute -top-3 left-8 bg-white px-3 text-xs font-black uppercase tracking-widest text-gray-300">机器的反馈</div>
            {{ appState.feedback }}
          </div>
        </div>

        <p v-if="error" class="text-red-500 text-sm font-medium text-center">{{ error }}</p>

        <!-- 历史记录 -->
        <div class="pt-8 border-t border-gray-100">
          <button 
            @click="toggleHistory"
            class="w-full flex items-center justify-center gap-2 text-gray-400 hover:text-black transition-colors py-2 uppercase text-xs font-black tracking-[0.2em]"
          >
            <History class="w-4 h-4" />
            {{ appState.showHistory ? '收起历史记忆' : '展开往日碎片' }}
          </button>

          <div v-if="appState.showHistory" class="mt-6 space-y-4 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
            <div 
              v-for="item in appState.history" 
              :key="item.day"
              class="bg-gray-50 rounded-2xl p-6 border border-gray-100 hover:border-gray-200 transition-all"
            >
              <div class="flex justify-between items-start mb-3">
                <span class="text-xs font-black text-gray-300 uppercase tracking-widest">DAY {{ item.day }}</span>
                <span class="text-[10px] text-gray-400 font-mono">{{ item.created_at.split(' ')[0] }}</span>
              </div>
              <p class="font-bold text-sm mb-2 text-gray-800">{{ item.question }}</p>
              <p class="text-gray-500 text-sm leading-relaxed">{{ item.answer }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 页脚 -->
    <div class="mt-8 text-gray-300 text-[10px] font-black uppercase tracking-[0.3em]">
      Design by Antigravity v5.0
    </div>

  </div>
</template>

<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

.animate-in {
  animation-duration: 0.6s;
  animation-fill-mode: both;
}

@keyframes fade-in {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes zoom-in {
  from { transform: scale(0.95); opacity: 0; }
  to { transform: scale(1); opacity: 1; }
}

@keyframes slide-in-from-bottom {
  from { transform: translateY(2rem); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

@keyframes slide-in-from-top {
  from { transform: translateY(-1rem); opacity: 0; }
  to { transform: translateY(0); opacity: 1; }
}

.fade-in { animation-name: fade-in; }
.zoom-in { animation-name: zoom-in; }
.slide-in-from-bottom-8 { animation-name: slide-in-from-bottom; }
.slide-in-from-top-4 { animation-name: slide-in-from-top; }

.custom-scrollbar::-webkit-scrollbar {
  width: 4px;
}
.custom-scrollbar::-webkit-scrollbar-track {
  background: transparent;
}
.custom-scrollbar::-webkit-scrollbar-thumb {
  background: #EEE;
  border-radius: 10px;
}
</style>
