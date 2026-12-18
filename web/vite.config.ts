import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// The backend (FastAPI) runs on :8000. `/api/events` is Server-Sent Events: it must
// stream through the proxy unbuffered and without a timeout.
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        timeout: 0,
        proxyTimeout: 0,
        configure: (proxy) => {
          proxy.on('proxyReq', (proxyReq, req) => {
            // A compressed SSE stream gets buffered by gzip; ask for identity.
            if (req.url?.startsWith('/api/events')) proxyReq.setHeader('accept-encoding', 'identity')
          })
          proxy.on('proxyRes', (proxyRes, req) => {
            if (!req.url?.startsWith('/api/events')) return
            proxyRes.headers['cache-control'] = 'no-cache, no-transform'
            proxyRes.headers['x-accel-buffering'] = 'no'
            delete proxyRes.headers['content-length']
          })
        },
      },
    },
  },
})
