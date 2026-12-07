<script setup lang="ts">
import {
  DateFormatter,
  getLocalTimeZone,
  CalendarDate,
  today,
} from "@internationalized/date";
import type { RangeDate } from "~/types";

const isSmOrLarger = useMediaQuery("(min-width: 640px)");

const df = new DateFormatter("id-ID", {
  dateStyle: "medium",
});

const selected = defineModel<RangeDate>({ required: true });

const ranges = [
  { label: "7 hari terakhir", days: 7 },
  { label: "14 hari terakhir", days: 14 },
  { label: "30 hari terakhir", days: 30 },
  { label: "3 bulan terakhir", months: 3 },
  { label: "6 bulan terakhir", months: 6 },
  { label: "1 tahun terakhir", years: 1 },
];

const toCalendarDate = (date: Date) => {
  return new CalendarDate(
    date.getFullYear(),
    date.getMonth() + 1,
    date.getDate(),
  );
};

const calendarRange = computed({
  get: () => ({
    start: selected.value.start
      ? toCalendarDate(selected.value.start)
      : undefined,
    end: selected.value.end ? toCalendarDate(selected.value.end) : undefined,
  }),
  set: (newValue: { start: CalendarDate | null; end: CalendarDate | null }) => {
    selected.value = {
      start: newValue.start
        ? newValue.start.toDate(getLocalTimeZone())
        : new Date(),
      end: newValue.end ? newValue.end.toDate(getLocalTimeZone()) : new Date(),
    };
  },
});

const isRangeSelected = (range: {
  days?: number;
  months?: number;
  years?: number;
}) => {
  if (!selected.value.start || !selected.value.end) return false;

  const currentDate = today(getLocalTimeZone());
  let startDate = currentDate.copy();

  if (range.days) {
    startDate = startDate.subtract({ days: range.days });
  } else if (range.months) {
    startDate = startDate.subtract({ months: range.months });
  } else if (range.years) {
    startDate = startDate.subtract({ years: range.years });
  }

  const selectedStart = toCalendarDate(selected.value.start);
  const selectedEnd = toCalendarDate(selected.value.end);

  return (
    selectedStart.compare(startDate) === 0 &&
    selectedEnd.compare(currentDate) === 0
  );
};

const selectRange = (range: {
  days?: number;
  months?: number;
  years?: number;
}) => {
  const endDate = today(getLocalTimeZone());
  let startDate = endDate.copy();

  if (range.days) {
    startDate = startDate.subtract({ days: range.days });
  } else if (range.months) {
    startDate = startDate.subtract({ months: range.months });
  } else if (range.years) {
    startDate = startDate.subtract({ years: range.years });
  }

  selected.value = {
    start: startDate.toDate(getLocalTimeZone()),
    end: endDate.toDate(getLocalTimeZone()),
  };
};
</script>

<template>
  <UPopover :content="{ align: 'start' }" :modal="true">
    <UButton
      color="neutral"
      variant="ghost"
      icon="i-lucide-calendar"
      class="data-[state=open]:bg-elevated group max-w-full min-w-0"
    >
      <span class="truncate">
        <template v-if="selected.start">
          <template v-if="selected.end">
            {{ df.format(selected.start) }} - {{ df.format(selected.end) }}
          </template>
          <template v-else>
            {{ df.format(selected.start) }}
          </template>
        </template>
        <template v-else> Pilih tanggal </template>
      </span>

      <template #trailing>
        <UIcon
          name="i-lucide-chevron-down"
          class="shrink-0 text-dimmed size-5 group-data-[state=open]:rotate-180 transition-transform duration-200"
        />
      </template>
    </UButton>

    <template #content>
      <div class="flex flex-col sm:flex-row items-stretch divide-y sm:divide-y-0 sm:divide-x divide-default max-w-[calc(100vw-1rem)] overflow-x-auto">
        <div class="grid grid-cols-2 gap-1 p-2 sm:p-0 sm:gap-0 sm:flex sm:flex-col sm:justify-center">
          <UButton
            v-for="(range, index) in ranges"
            :key="index"
            :label="range.label"
            color="neutral"
            variant="ghost"
            size="xs"
            class="rounded sm:rounded-none px-2.5 sm:px-4 justify-start"
            :class="[
              isRangeSelected(range) ? 'bg-elevated' : 'hover:bg-elevated/50',
            ]"
            truncate
            @click="selectRange(range)"
          />
        </div>

        <UCalendar
          v-model="calendarRange"
          locale="id-ID"
          class="p-2"
          :number-of-months="isSmOrLarger ? 2 : 1"
          range
        />
      </div>
    </template>
  </UPopover>
</template>
