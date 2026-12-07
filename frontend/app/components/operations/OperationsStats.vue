<script setup lang="ts">
import type { Period, RangeDate, Stat } from "~/types";

const props = defineProps<{
  period: Period;
  range: RangeDate;
}>();

const { data: stats, pending } = await useAsyncData<Stat[]>(
  "operations-stats",
  async () => {
    const { get } = useApi();
    const res = await get<{ stats: Stat[] }>("/stats/operations");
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
  <div v-if="pending" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
    <USkeleton v-for="i in 4" :key="i" class="h-28 rounded-xl" />
  </div>

  <UPageGrid v-else class="grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-6 lg:gap-px">
    <UPageCard
      v-for="(stat, index) in stats"
      :key="index"
      :icon="stat.icon"
      :title="stat.title"
      :to="stat.to"
      variant="subtle"
      :ui="{
        container: 'gap-y-1.5',
        wrapper: 'items-start',
        leading:
          'p-2.5 rounded-full bg-primary/10 ring ring-inset ring-primary/25 flex-col',
        title: 'font-normal text-muted text-xs uppercase',
      }"
      class="rounded-lg lg:rounded-none lg:first:rounded-l-lg lg:last:rounded-r-lg hover:z-1"
    >
      <div class="flex items-center gap-2">
        <span class="text-2xl font-semibold text-highlighted">
          {{ stat.value }}
        </span>

        <!-- <UBadge
          :color="stat.variation > 0 ? 'success' : 'error'"
          variant="subtle"
          class="text-xs"
        >
          {{ stat.variation > 0 ? "+" : "" }}{{ stat.variation }}%
        </UBadge> -->
      </div>
    </UPageCard>
  </UPageGrid>
</template>
