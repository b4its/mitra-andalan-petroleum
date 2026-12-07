<script setup lang="ts">
import type { AuthFormField, FormSubmitEvent } from '@nuxt/ui'
import { z } from 'zod'
import type { Role } from '~/types'

const toast = useToast()
const router = useRouter()
const { setUser } = useAuth()
const { firstAllowedRoute, fetchMyPermissions } = useRbac()
const { post, get } = useApi()

interface Account {
  id: string
  name: string
  email: string
  role: string
  password: string
}

const { data: accounts } = await useAsyncData<Account[]>(
  'login-accounts',
  () => get<Account[]>('/profiles/demo'),
  { default: () => [], lazy: true }
)

const schema = z.object({
  email: z.email('Email tidak valid'),
  password: z.string().min(6, 'Minimal 6 karakter')
})

type Schema = z.output<typeof schema>

const fields: AuthFormField[] = [
  {
    name: 'email',
    type: 'email',
    label: 'Email',
    placeholder: 'Masukkan email',
    required: true
  },
  {
    name: 'password',
    type: 'password',
    label: 'Kata Sandi',
    placeholder: 'Masukkan kata sandi',
    required: true
  }
]

const loading = ref(false)

const authFormRef = useTemplateRef('authFormRef')

function fillEmail(email: string) {
  const formRef = authFormRef.value
  if (formRef) {
    formRef.state.email = email
  }
}

async function onSubmit(event: FormSubmitEvent<Schema>) {
  loading.value = true

  try {
    const result = await post<
      {
        id: string
        name: string
        email: string
        role: string
        token: string
        logged_in_at: string
        allowed_roles?: Role[]
        permissions?: Record<string, string[]>
      },
      {
        email: string
        password: string
      }
    >('/auth/login', {
      email: event.data.email,
      password: event.data.password
    })

    setUser({
      id: result.id,
      email: result.email,
      name: result.name,
      password: event.data.password,
      role: result.role as Role,
      token: result.token,
      loggedInAt: result.logged_in_at,
      allowed_roles: result.allowed_roles,
      permissions: result.permissions
    })

    await fetchMyPermissions(true)

    toast.add({
      title: 'Berhasil Masuk',
      icon: 'i-lucide-check-circle',
      description: `Selamat datang, ${result.name}! (${result.role})`,
      color: 'success'
    })

    router.push(firstAllowedRoute())
  } catch (err: unknown) {
    toast.add({
      title: 'Login Gagal',
      description: (err as Error).message || 'Email atau kata sandi salah.',
      color: 'error'
    })
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="min-h-dvh flex items-center justify-center px-4 py-8 sm:py-12">
    <UPageCard class="w-full max-w-md">
      <UAuthForm
        ref="authFormRef"
        title="Masuk MAP"
        description="Login dengan akun Anda"
        icon="i-lucide-log-in"
        :schema="schema"
        :fields="fields"
        :loading="loading"
        :submit="{ label: 'Masuk' }"
        @submit="onSubmit"
      />

      <template #footer>
        <div class="text-xs text-muted space-y-1.5">
          <p class="font-medium">
            Akun terdaftar di sistem:
          </p>
          <p
            v-for="acc in accounts"
            :key="acc.id"
            class="flex flex-wrap items-baseline gap-x-1.5 gap-y-0.5"
          >
            <span class="shrink-0">{{ acc.role }}:</span>
            <button
              type="button"
              class="text-left break-all underline hover:text-primary"
              @click="fillEmail(acc.email)"
            >
              {{ acc.email }} || {{ acc.password }}
            </button>
          </p>
        </div>
      </template>
    </UPageCard>
  </div>
</template>
