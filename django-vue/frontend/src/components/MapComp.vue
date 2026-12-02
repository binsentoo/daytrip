<template>
  <div class="bg-white shadow-xl ring-1 ring-gray-900/5 rounded-lg p-4">
    <div class="flex items-center justify-between mb-3">
      <p class="text-base font-semibold text-navy">Map</p>
      <span class="text-xs text-gray-400">{{ activities.length }} stops</span>
    </div>
    <img v-if="mapUrl" :src="mapUrl" alt="Activity route map" class="rounded-lg" />
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import axios from 'axios'


const GEOAPIFY_KEY = import.meta.env.VITE_GEOAPIFY_API_KEY
const props = defineProps({ code: String })
const activities = ref([])
const mapUrl = ref('')

async function fetchActivities() {
  try {
    const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000'
    const response = await axios.get(`${API_BASE}/api/daytrips/${props.code}/`)
    activities.value = response.data.activities.filter(a => a.lat && a.lng)
    initMap()
  } catch (error) {
    console.error('Error fetching activities:', error)
  }
}

function initMap() {
  const url = new URL("https://maps.geoapify.com/v1/staticmap?");
  url.searchParams.set('apiKey', GEOAPIFY_KEY);
  url.searchParams.set('style', 'osm-bright');

  const markersParam = activities.value
  .map((activity, index) => {
    return `lonlat:${activity.lng},${activity.lat};type:circle;text:${index + 1}`
  })
  .join('|')

  url.searchParams.set('marker', markersParam);
  
  mapUrl.value = url.toString();
}

onMounted(() => {
  fetchActivities()
})
</script>