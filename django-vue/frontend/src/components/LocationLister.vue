<template>
  <div class="relative bg-white p-4 shadow-xl ring-1 ring-gray-900/5 rounded-lg">
    <div class="items-center flex justify-between mb-2">
      <p class="font-serif font-bold text-xl">Activities</p>
        <div v-if="mode === 'list'" class="flex items-center gap-2">
          <Button class="bg-brand-orange text-xs rounded-lg" @click="addPlace">
            <i class="ti ti-plus text-sm"></i> Add Activity
          </Button>
          <Button class="bg-navy hover:bg-navy/90 text-xs rounded-lg" :disabled="!canPlan" @click="planTrip()">
            <i class="ti ti-route text-sm"></i> {{ planning ? 'Planning...' : 'Plan DayTrip' }}
          </Button>
      </div>
    </div>

    <p v-if="planError && mode !== 'form'" class="text-sm text-red-600 mb-2">{{ planError }}</p>

    <!-- daystart and dayend form-->
    <Field v-if="mode === 'list'" orientation="horizontal">
      <div class="flex flex-1 flex-col gap-2">
        <FieldLabel for="day-starts">Day starts</FieldLabel>
        <Input id="day-starts" type="time" v-model="dayStart" />
      </div>
      <div class="flex flex-1 flex-col gap-2">
        <FieldLabel for="day-ends">Day ends</FieldLabel>
        <Input id="day-ends" type="time" v-model="dayEnd" />
      </div>
    </Field>

    <!-- timeline -->
    <ul v-if="mode === 'list'" class="flex flex-col mt-5">
      <li v-for="(activity, index) in activities" :key="activity.id">
        <div class="flex flex-row justify-between">
          <p class="hover:text-red-400 hover:line-through inline-block font-semibold font-serif text-xl" @click="deleteActivity(activity.id)"> {{ activity.name }} </p>
          <p class="text-md"> {{ activity.start_time?.slice(0, 5) || 'No time yet' }}</p>
        </div>
        <i class="ti ti-map-pin text-sm mr-1"></i>{{ activity.location }}
        <p class="text-xs"><i>{{ activity.note }}</i></p>
        <Separator v-if="index < activities.length - 1" class="my-2"/>
      </li>
    </ul>

    <!-- add location form -->
    <div v-if="mode === 'form'">
      <FieldSet class="mt-2">
        <Field class="relative">
          <FieldLabel>Address</FieldLabel>
              <Input v-model="placeAddr" @input="onAddressInput" autocomplete="off" />
              <ul v-if="showSuggestions && suggestions.length"
                  class="absolute z-10 top-full left-0 right-0 bg-white border rounded-md shadow-md max-h-60 overflow-y-auto">
                <li v-for="item in suggestions" :key="item.place_id"
                    class="px-3 py-2 text-sm cursor-pointer hover:bg-gray-100"
                    @mousedown.prevent="selectSuggestion(item)">
                  {{ item.formatted }}
                </li>
            </ul>
        </Field>
        <Field>
          <FieldLabel>Place</FieldLabel>
          <Input required maxlength="48" size="48" v-model="placeName"/>
        </Field>
        <Field>
          <FieldLabel>Priority</FieldLabel>
          <FieldDescription>Choose priority for planner.</FieldDescription>
          <ToggleGroup type="single" v-model="placePriority" variant="outline">
            <ToggleGroupItem value="MUST">
              MUST
            </ToggleGroupItem>
            <ToggleGroupItem value="WANT">
              WANT
            </ToggleGroupItem>
            <ToggleGroupItem value="OPT">
              OPTIONAL
            </ToggleGroupItem>
          </ToggleGroup>
        </Field>
        <Field orientation="horizontal">
          <FieldLabel>Duration (min)</FieldLabel>
          <Input required type="number" v-model="placeDuration" />
          <FieldLabel>Opens at</FieldLabel>
          <Input type="time" v-model="placeOpensAt" />
          <FieldLabel>Closes at</FieldLabel>
          <Input type="time" v-model="placeClosesAt" />
        </Field>
        <FieldDescription>The planner will not schedule your activity outside of listed hours.</FieldDescription>
        <Field>
          <FieldLabel>Description</FieldLabel>
          <Textarea placeholder="A great fusion restaurant. $20-30 per!" v-model="description"/>
        </Field>
        <Field orientation="horizontal">
          <Button @click="createLocation">Create Activity</Button>
          <Button variant="secondary" @click="cancel">Cancel</Button>
        </Field>
      </FieldSet>
    </div>

    <!--preview view-->
    <div v-if="mode === 'preview' && planResult">
      <div class="rounded-lg bg-orange-100 px-3 py-2 text-sm font-semibold">
        Preview only. Nothing is saved until you use this plan.
      </div>

      <p v-if="!planResult.plan.length" class="mt-4 text-sm">
        None of your activities fit in this day. Try a longer day or fewer stops.
      </p>

      <template v-else>
        <div class="mt-3 flex flex-wrap justify-between gap-2 text-sm text-gray-600">
          <span>{{ planResult.plan.length }} stops &middot; {{ planResult.total_travel_min }} min driving &middot; {{ totalWait }} min waiting</span>
          <span>{{ formatTime(planResult.plan[0].start_time) }} to {{ formatTime(planResult.finish) }}</span>
        </div>

        <ul class="flex flex-col mt-4">
          <li v-for="(stop, i) in planResult.plan" :key="stop.id" class="mb-3">
            <p v-if="i > 0" class="text-xs text-gray-600 ml-2 pl-3 border-l-2 border-dashed border-gray-400 my-1">
              {{ stop.travel_min }} min drive
            </p>
            <p v-if="stop.wait_min > 0" class="text-xs font-semibold bg-orange-100 rounded px-2 py-1 my-1">
              Wait {{ stop.wait_min }} min until it opens
            </p>
            <div class="flex flex-row justify-between">
              <p class="font-semibold font-serif text-xl">{{ stop.name }}</p>
              <p class="text-md">{{ formatTime(stop.start_time) }} - {{ formatTime(stop.depart_time) }}</p>
            </div>
            <p class="text-sm"><i class="ti ti-map-pin text-sm mr-1"></i>{{ locationFor(stop.id) }}</p>
          </li>
        </ul>
      </template>

      <div v-if="planResult.dropped.length" class="mt-4">
        <p class="text-sm font-bold">Not in the plan ({{ planResult.dropped.length }})</p>
        <ul>
          <li v-for="d in planResult.dropped" :key="d.id" class="text-sm">
            <strong>{{ d.name }}</strong> &middot; <span class="text-gray-600">{{ d.reason }}</span>
          </li>
        </ul>
      </div>

      <div v-if="planResult.skipped.length" class="mt-4">
        <p class="text-sm font-bold">Needs a location ({{ planResult.skipped.length }})</p>
        <ul>
          <li v-for="s in planResult.skipped" :key="s.id" class="text-sm">
            <strong>{{ s.name }}</strong> &middot; <span class="text-gray-600">Pick an address suggestion so the planner can place it.</span>
          </li>
        </ul>
      </div>

      <div class="flex gap-2 mt-5">
        <Button class="bg-brand-orange" :disabled="planning || !planResult.plan.length" @click="planTrip(true)">
          Use this plan
        </Button>
        <Button variant="secondary" @click="discardPlan">Discard</Button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed } from 'vue';
import axios from 'axios';
import { Button } from '@/components/ui/button';
import { Separator } from '@/components/ui/separator';
import { Field, FieldSet, FieldDescription, FieldLabel, FieldGroup } from '@/components/ui/field';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { ToggleGroup, ToggleGroupItem } from '@/components/ui/toggle-group'

const props = defineProps({
  code: String,
})

onMounted(() => {
  fetchActivities()
})

const mode = ref('list')
const activities = ref([])

const placeName = ref('')
const placeAddr = ref('')
const placeLat = ref('')
const placeLng = ref('')
const placeDuration = ref(60)
const placeOpensAt = ref('')
const placeClosesAt = ref('')
const placePriority = ref('WANT')
const description = ref('')

const planning = ref(false)
const planResult = ref(null)
const planError = ref('')

const dayStart = ref('09:00')
const dayEnd = ref('21:00')

function toMinutes(hhmm) {
  if (!hhmm) return null
  const [h, m] = hhmm.split(':').map(Number)
  return h * 60 + m
}

const dayWindowValid = computed(() => {
  const start = toMinutes(dayStart.value)
  const end = toMinutes(dayEnd.value)
  return start !== null && end !== null && end > start
})

function formatTime(totalMinutes) {
  const hours24 = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;

  const period = hours24 >= 12 ? 'PM' : 'AM';
  const hours12 = hours24 % 12 || 12; // Converts 0 to 12 for midnight and 13-23 to 1-11
  const paddedMinutes = String(minutes).padStart(2, '0');

  return `${hours12}:${paddedMinutes} ${period}`;
}

const placeableCount = computed(
  () => activities.value.filter(a => a.lat != null && a.lng != null).length
)

const canPlan = computed(
  () => placeableCount.value >= 2 && dayWindowValid.value && !planning.value
)

// total minutes spent waiting for places to open, summed over the plan
const totalWait = computed(
  () => planResult.value?.plan.reduce((sum, stop) => sum + stop.wait_min, 0) ?? 0
)

// plan entries only carry an id, so look the address up in the activity list
function locationFor(id) {
  return activities.value.find(a => a.id === id)?.location ?? ''
}

const GEOAPIFY_KEY = import.meta.env.VITE_GEOAPIFY_API_KEY

let searchTimer;

function onAddressInput() {
  placeLat.value = null;
  placeLng.value = null;

  clearTimeout(searchTimer);

  if (placeAddr.value.trim().length < 3) {
    suggestions.value = [];
    return;
  }

  searchTimer = setTimeout(() => {
    searchPlaces(placeAddr.value)
  }, 500);
}

let requestId = 0;
const suggestions = ref([])
const showSuggestions = ref(false)

async function searchPlaces(text) {
  const currentRequestId = ++requestId;

  try {
    const url = new URL("https://api.geoapify.com/v1/geocode/autocomplete");
    url.searchParams.set('text', text);
    url.searchParams.set('apiKey', GEOAPIFY_KEY);
    url.searchParams.set('format', 'json');
    url.searchParams.set('limit', 5);

    const response = await axios.get(url.toString());

    if (currentRequestId !== requestId) { // skip if request is now outdated
      return;
    }

    suggestions.value = response.data.results || []
    showSuggestions.value = true

  } catch(error) {
    console.log('Autocomplete error:', error);
  }
}

async function selectSuggestion(item) {
  placeAddr.value = item.formatted
  placeLat.value = item.lat
  placeLng.value = item.lon
  placeName.value = item.name ?? item.formatted ?? ''
  showSuggestions.value = false
  suggestions.value = []

  try {
    const url = new URL("https://api.geoapify.com/v2/place-details");
    url.searchParams.set('lat', item.lat);
    url.searchParams.set('lon', item.lon);
    url.searchParams.set('apiKey', GEOAPIFY_KEY);

    const response = await axios.get(url.toString());

    console.log(response.data);
    if (response.data.features?.[0]?.properties.opening_hours != null) {
      console.log(response.data.features?.[0]?.properties.opening_hours) // TODO: AUTOFILL OPENING/CLOSING HOURS
    }
  } catch (error) {
    console.error('Place details error:', error.response?.status || error.message)
  }
}

function addPlace() {
  mode.value = 'form'
}

async function fetchActivities() {
  try {
    const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
    const response = await axios.get(`${API_BASE}/api/daytrips/${props.code}/`)
    activities.value = response.data.activities.sort((a, b) =>
      (a.start_time ?? '').localeCompare(b.start_time ?? '')
    );
  } catch (error) {
    console.error('Error fetching activities:', error);
  }
}

async function createLocation() {
  try {
    const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
    const response = await axios.post(`${API_BASE}/api/activity/`, {
      name: placeName.value,
      location: placeAddr.value,
      lat: placeLat.value ? parseFloat(placeLat.value) : null,
      lng: placeLng.value ? parseFloat(placeLng.value) : null,
      opens_at: placeOpensAt.value || null,
      closes_at: placeClosesAt.value || null,
      duration_min: Number(placeDuration.value),
      priority: placePriority.value,
      note: description.value,
      daytrip: props.code,
    })
    console.log(response);
    cancel()
    fetchActivities()
  } catch(error) {
    // TODO, FIXME display error
    console.error('Create location error:', error.response?.data || error.message)
  }
}

function cancel() {
  placeName.value = ''
  placeAddr.value = ''
  placeLat.value = null
  placeLng.value = null
  placeDuration.value = 60
  suggestions.value = []
  showSuggestions.value = false
  placeOpensAt.value = ''
  placeClosesAt.value = ''
  placePriority.value = 'WANT'
  description.value = ''
  mode.value = 'list'
}

async function deleteActivity(id) {
  try {
    const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
    await axios.delete(`${API_BASE}/api/activity/${id}/`);
    fetchActivities();
  } catch(error) {
    console.error('Delete activity error:', error.response?.data || error.message)
  }
}

async function planTrip(apply = false) {
  planning.value = true
  planError.value = ''
  try {
    const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
    const response = await axios.post(`${API_BASE}/api/daytrips/${props.code}/plan/`, {
      day_start_min: toMinutes(dayStart.value),
      day_end_min: toMinutes(dayEnd.value),
      speed_kmh: 30,
      apply,
    })

    if (apply) {
      // saved: leave the preview and reload the list, which now has the planned times
      planResult.value = null
      await fetchActivities()
      mode.value = 'list'
    } else {
      planResult.value = response.data
      mode.value = 'preview'
    }
  } catch (error) {
    planError.value =
      error.response?.data?.day_end_min?.[0] ||
      error.response?.data?.detail ||
      'Could not plan the day.'
    console.error('Plan error:', error.response?.status, error.response?.data || error.message)
  } finally {
    planning.value = false
  }
}

function discardPlan() {
  planResult.value = null
  planError.value = ''
  mode.value = 'list'
}
</script>