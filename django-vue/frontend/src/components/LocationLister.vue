<template>
  <div class="relative bg-white p-4 shadow-xl ring-1 ring-gray-900/5 rounded-lg">
    <div class="items-center flex justify-between mb-2">
      <p class="font-serif font-bold text-xl">Activities</p>
        <div v-if="!addingLocation" class="flex items-center gap-2">
          <Button class="bg-brand-orange text-xs rounded-lg" @click="addPlace">
            <i class="ti ti-plus text-sm"></i> Add Activity
          </Button>
          <Button class="bg-navy hover:bg-navy/90 text-xs rounded-lg" :disabled="!canPlan" @click="planTrip">
            <i class="ti ti-route text-sm"></i> Plan DayTrip
          </Button>
      </div>
    </div>
    <!-- timeline -->
    <ul v-if="!addingLocation" class="flex flex-col">
      <li v-for="(activity, index) in activities"> 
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
    <div v-if="addingLocation">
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
        <Field orientation="horizontal">
          <FieldLabel>Place</FieldLabel>
          <Input required maxlength="48" size="48" v-model="placeName"/>
          <FieldLabel>Time (ignored)</FieldLabel>
          <Input type="time" v-model="placeTime" />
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

const activities = ref([])
const addingLocation = ref(false)

const placeName = ref('')
const placeTime = ref('')
const placeAddr = ref('')
const placeLat = ref('')
const placeLng = ref('')
const placeDuration = ref(60)
const placeOpensAt = ref('')
const placeClosesAt = ref('')
const placePriority = ref('WANT')
const description = ref('')

const planning = ref(false)

const placeableCount = computed(
  () => activities.value.filter(a => a.lat != null && a.lng != null).length
)

const canPlan = computed(() => placeableCount.value >= 2 && !planning.value)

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

  const url = new URL("https://api.geoapify.com/v2/place-details");
    url.searchParams.set('lat', item.lat);
    url.searchParams.set('lon', item.lon);
    url.searchParams.set('apiKey', GEOAPIFY_KEY);

    const response = await axios.get(url.toString());

    console.log(response.data);
    if (response.data.features?.[0]?.properties.opening_hours != null) {
      console.log(response.data.features?.[0]?.properties.opening_hours)
    }

}

function addPlace() {
  addingLocation.value = true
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
      start_time: placeTime.value || null,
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
  placeTime.value = ''
  placeAddr.value = ''
  placeLat.value = null
  placeLng.value = null
  placeDuration.value = 60
  suggestions.value = []
  placeOpensAt.value = ''
  placeClosesAt.value = ''
  placePriority.value = 'WANT'
  description.value = ''
  addingLocation.value = false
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

const planResult = ref(null)
const planError = ref('')
async function planTrip() {
  try {
    const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
    const response = await axios.post(`${API_BASE}/api/daytrips/${props.code}/plan/`, {
      
    })
    planResult.value = response.data;
    console.log(JSON.stringify(planResult.value, null, 2))
  } catch(error) {
    console.error('Plan error:', error.response?.status, error.response?.data || error.message)
  }
}

</script>