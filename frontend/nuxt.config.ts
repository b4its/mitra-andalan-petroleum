// https://nuxt.com/docs/api/configuration/nuxt-config
export default defineNuxtConfig({
  modules: ['@nuxt/eslint', '@nuxt/ui', '@vueuse/nuxt', 'nuxt-pdfmake'],

  devtools: {
    enabled: true
  },

  css: ['~/assets/css/main.css'],

  routeRules: {
    '/api/**': {
      cors: true
    }
  },

  devServer: {
    port: 3012
  },

  compatibilityDate: '2026-06-30',

  vite: {
    optimizeDeps: {
      include: [
        '@internationalized/date',
        'chart.js',
        'date-fns',
        'maska/vue',
        'pdfmake/build/pdfmake', // CJS
        'pdfmake/build/vfs_fonts', // CJS
        'vue-chartjs',
        'zod'
      ]
    }
  },

  eslint: {
    config: {
      stylistic: {
        commaDangle: 'never',
        braceStyle: '1tbs'
      }
    }
  },

  icon: {
    clientBundle: {
      scan: true,
      icons: [
        // Referenced only in TypeScript files (composables/useRbac.ts)
        'lucide:shield',
        // Referenced dynamically from backend API responses (stats.py, rbac_catalog.py)
        'lucide:activity',
        'lucide:alert-circle',
        'lucide:bar-chart-2',
        'lucide:clipboard-check',
        'lucide:clipboard-list',
        'lucide:clock-3',
        'lucide:factory',
        'lucide:file-check',
        'lucide:file-minus',
        'lucide:shopping-bag',
        // @nuxt/ui default icons not statically referenced in app .vue files
        'lucide:arrow-down',
        'lucide:arrow-up',
        'lucide:arrow-up-right',
        'lucide:chevrons-left',
        'lucide:chevrons-right',
        'lucide:copy-check',
        'lucide:ellipsis',
        'lucide:folder',
        'lucide:folder-open',
        'lucide:grip-vertical',
        'lucide:hash',
        'lucide:lightbulb',
        'lucide:menu',
        'lucide:minus',
        'lucide:panel-left-close',
        'lucide:panel-left-open',
        'lucide:terminal'
      ]
    }
  }
})
