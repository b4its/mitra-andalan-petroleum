<script setup lang="ts">
defineProps<{
  stats: {
    title: string
    icon: string
    value: number | string
    to: string
  }[]
}>()

function isCurrency(stat: { title: string, value: number | string }): boolean {
  return stat.title === 'Total Revenue' && typeof stat.value === 'number'
}

function displayValue(stat: { title: string, value: number | string }): string {
  return String(stat.value)
}
</script>

<template>
  <div class="grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 sm:gap-4">
    <UCard
      v-for="(stat, index) in stats"
      :key="index"
      variant="subtle"
      class="min-w-0 hover:z-1"
    >
      <template #header>
        <div class="flex items-center gap-2 min-w-0">
          <div class="p-2.5 shrink-0 rounded-full bg-primary/10 ring ring-inset ring-primary/25">
            <UIcon :name="stat.icon" class="size-5 text-primary" />
          </div>
          <p class="truncate font-normal text-muted text-xs uppercase">
            {{ stat.title }}
          </p>
        </div>
      </template>
      <CurrencyText
        v-if="isCurrency(stat)"
        :value="stat.value"
        size="lg"
        class="font-semibold text-highlighted"
      />
      <span v-else class="text-2xl font-semibold text-highlighted">
        {{ displayValue(stat) }}
      </span>
    </UCard>
  </div>
</template>
