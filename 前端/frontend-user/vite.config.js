import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import Components from 'unplugin-vue-components/vite'
import { ElementPlusResolver } from 'unplugin-vue-components/resolvers'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd())
  const target = env.VITE_BACKEND_URL || 'http://127.0.0.1:5000'
  const proxy = { '/api': target, '/static': target }
  return {
    base: './',
    plugins: [vue(), Components({ resolvers: [ElementPlusResolver()], dts: false })],
    server: { port: 5001, strictPort: true, proxy },
    preview: { proxy },
    build: {
      outDir: fileURLToPath(new URL('../../backend/app/static/user/', import.meta.url)),
      emptyOutDir: true
    },
    define: {
      __APP_TITLE__: JSON.stringify(env.VITE_APP_TITLE || '音乐推荐系统')
    },
    css: { preprocessorOptions: { scss: { api: 'modern-compiler' } } }
  }
})
