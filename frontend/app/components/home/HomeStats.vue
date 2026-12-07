<script setup lang="ts">
import type { Period, RangeDate, Stat } from "~/types";

const props = defineProps<{
  period: Period;
  range: RangeDate;
}>();

const { data: stats, pending } = await useAsyncData<Stat[]>(
  "home-stats",
  async () => {
    const { get } = useApi();
    const res = await get<{ stats: Stat[] }>("/stats/home");
    return (res.stats || []).map((s: Stat) => ({
      title: s.title,
      icon: s.icon,
      value: s.value,
      variation: s.variation,
      to: s.to,
    }));
  },
  { watch: [() => props.period, () => props.range], default: () => [] },
);
</script>

<template>
  <div v-if="pending" class="grid grid-cols-1 sm:grid-cols-2 gap-4 lg:grid-cols-4">
    <USkeleton v-for="i in 4" :key="i" class="h-28 rounded-xl" />
  </div>

  <UPageGrid v-else class="grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6 lg:gap-px">
    <UPageCard
      v-for="(stat, index) in stats"
      :key="index"
      :icon="stat.icon"
      :title="stat.title"
      to="/customers"
      variant="subtle"
      :ui="{
        container: 'gap-y-1.5 min-w-0',
        wrapper: 'items-start min-w-0',
        leading:
          'p-2.5 rounded-full bg-primary/10 ring ring-inset ring-primary/25 flex-col shrink-0',
        title: 'font-normal text-muted text-xs uppercase',
      }"
      class="rounded-lg lg:rounded-none lg:first:rounded-l-lg lg:last:rounded-r-lg hover:z-1 min-w-0"
    >
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <span class="text-xl sm:text-2xl font-semibold text-highlighted truncate">
          {{ stat.value }}
        </span>

        <UBadge
          :color="stat.variation > 0 ? 'success' : 'error'"
          variant="subtle"
          class="text-xs shrink-0"
        >
          {{ stat.variation > 0 ? "+" : "" }}{{ stat.variation }}%
        </UBadge>
      </div>
    </UPageCard>
  </UPageGrid>
</template>
