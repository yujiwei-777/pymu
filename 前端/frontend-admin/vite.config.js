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
    server: { port: 5002, strictPort: true, proxy },
    preview: { proxy },
    build: {
      outDir: fileURLToPath(new URL('../../backend/app/static/admin/', import.meta.url)),
      emptyOutDir: true
    },
    css: { preprocessorOptions: { scss: { api: 'modern-compiler' } } },
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url))
      }
    }
  }
})
