<script setup lang="ts">
import { computed, onBeforeUnmount, ref, shallowRef, watch } from 'vue'
import {
  Room,
  RoomEvent,
  Track,
  type Participant,
  type RemoteParticipant,
  type RemoteTrack,
  type RemoteTrackPublication,
} from 'livekit-client'
import { fetchVoiceToken } from '../api'
import { voiceUi } from '../voiceUi'

type CallState = 'idle' | 'connecting' | 'live' | 'error'

const state = ref<CallState>('idle')
const muted = ref(false)
const speaking = ref(false)
const lastHeard = ref('')
const error = ref('')
const room = shallowRef<Room | null>(null)

const label = computed(() => {
  if (state.value === 'connecting') return 'Connecting…'
  if (state.value === 'live') return muted.value ? 'Muted' : 'Listening'
  if (state.value === 'error') return 'Retry call'
  return 'Talk to Strg+Z'
})

watch(
  [state, speaking],
  () => {
    voiceUi.live = state.value === 'live'
    voiceUi.speaking = state.value === 'live' && speaking.value
  },
  { immediate: true },
)

function onTrackSubscribed(
  track: RemoteTrack,
  _pub: RemoteTrackPublication,
  _participant: RemoteParticipant,
) {
  if (track.kind !== Track.Kind.Audio) return
  const el = track.attach()
  el.autoplay = true
  el.dataset.strgzVoice = '1'
  document.body.appendChild(el)
}

function onTrackUnsubscribed(track: RemoteTrack) {
  track.detach().forEach((el) => el.remove())
}

function onActiveSpeakers(speakers: Participant[]) {
  speaking.value = speakers.some((s) => !s.isLocal)
}

async function connect() {
  if (state.value === 'connecting' || state.value === 'live') return
  state.value = 'connecting'
  error.value = ''
  lastHeard.value = ''
  try {
    const creds = await fetchVoiceToken()
    const r = new Room({ adaptiveStream: true, dynacast: true })
    r.on(RoomEvent.TrackSubscribed, onTrackSubscribed)
    r.on(RoomEvent.TrackUnsubscribed, onTrackUnsubscribed)
    r.on(RoomEvent.ActiveSpeakersChanged, onActiveSpeakers)
    r.on(RoomEvent.Disconnected, () => {
      cleanup(false)
      state.value = 'idle'
    })
    r.on(RoomEvent.TranscriptionReceived, (segments) => {
      const text = segments.map((s) => s.text).filter(Boolean).join(' ').trim()
      if (text) lastHeard.value = text
    })
    await r.connect(creds.url, creds.token)
    await r.localParticipant.setMicrophoneEnabled(true)
    room.value = r
    muted.value = false
    state.value = 'live'
  } catch (e) {
    cleanup(false)
    error.value = e instanceof Error ? e.message : String(e)
    state.value = 'error'
  }
}

function cleanup(resetState: boolean) {
  document.querySelectorAll('audio[data-strgz-voice]').forEach((el) => el.remove())
  const r = room.value
  room.value = null
  if (r) {
    r.removeAllListeners()
    void r.disconnect()
  }
  speaking.value = false
  muted.value = false
  if (resetState) state.value = 'idle'
}

async function toggleMute() {
  const r = room.value
  if (!r || state.value !== 'live') return
  const next = !muted.value
  await r.localParticipant.setMicrophoneEnabled(!next)
  muted.value = next
}

function hangUp() {
  cleanup(true)
}

function onPrimary() {
  if (state.value === 'live') hangUp()
  else void connect()
}

onBeforeUnmount(() => cleanup(false))
</script>

<template>
  <div class="voice" :class="[state, { speaking, muted }]">
    <button
      type="button"
      class="btn voice-btn"
      :class="{ primary: state === 'idle' || state === 'error', live: state === 'live' }"
      :disabled="state === 'connecting'"
      :title="error || 'LiveKit voice with Mazed Percept-1'"
      @click="onPrimary"
    >
      <span class="pulse" aria-hidden="true" />
      <span>{{ label }}</span>
    </button>
    <template v-if="state === 'live'">
      <button type="button" class="btn small ghost" @click="toggleMute">
        {{ muted ? 'Unmute' : 'Mute' }}
      </button>
      <span v-if="lastHeard" class="mono heard" :title="lastHeard">{{ lastHeard }}</span>
    </template>
    <span v-else-if="error" class="mono err" :title="error">{{ error }}</span>
  </div>
</template>

<style scoped>
.voice {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
  max-width: 24rem;
}
.voice-btn {
  position: relative;
  flex: none;
  height: 2rem;
  padding: 0 0.95rem;
  border-radius: var(--radius-pill);
  box-shadow: none;
}
.voice-btn.live {
  color: var(--text);
  background: var(--surface-3);
  border-color: var(--line-strong);
}
.pulse {
  width: 0.4rem;
  height: 0.4rem;
  border-radius: 50%;
  background: var(--ink);
  flex: none;
}
.voice.idle .pulse,
.voice.error .pulse {
  background: var(--ink);
}
.voice.connecting .pulse {
  background: var(--amber);
  animation: blink 1.1s ease-in-out infinite;
}
.voice.live .pulse {
  background: var(--green);
}
.voice.live.speaking .pulse {
  animation: speak 0.9s ease-in-out infinite;
}
.voice.live.muted .pulse {
  background: var(--amber);
  animation: none;
}
.voice.error .voice-btn {
  border-color: rgba(251, 44, 54, 0.45);
}
.heard,
.err {
  font-size: 0.72rem;
  color: var(--text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}
.err {
  color: var(--red);
}
@keyframes blink {
  50% {
    opacity: 0.35;
  }
}
@keyframes speak {
  0%,
  100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.35);
    opacity: 0.7;
  }
}
</style>
