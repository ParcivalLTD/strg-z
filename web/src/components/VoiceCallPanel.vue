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
import { fetchVoiceToken, params } from '../api'
import { voiceUi } from '../voiceUi'
import ServiceGlyph from './ServiceGlyph.vue'

type CallState = 'idle' | 'connecting' | 'live' | 'error'

const state = ref<CallState>('idle')
const phase = ref('')
const muted = ref(false)
const speaking = ref(false)
const lastHeard = ref('')
const error = ref('')
const room = shallowRef<Room | null>(null)

const label = computed(() => {
  if (state.value === 'connecting') return phase.value || 'Connecting…'
  if (state.value === 'live') return muted.value ? 'Muted · Hang up' : 'Listening · Hang up'
  if (state.value === 'error') return 'Try voice again'
  return 'Talk'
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

function withTimeout<T>(promise: Promise<T>, ms: number, msg: string): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const id = setTimeout(() => reject(new Error(msg)), ms)
    promise.then(
      (v) => {
        clearTimeout(id)
        resolve(v)
      },
      (err) => {
        clearTimeout(id)
        reject(err)
      },
    )
  })
}

async function openRoom(relayOnly: boolean) {
  phase.value = relayOnly ? 'Connecting (TLS)…' : 'Connecting…'
  const creds = await withTimeout(fetchVoiceToken(), 6000, 'voice token timeout')
  const r = new Room({ adaptiveStream: true, dynacast: true })
  room.value = r
  r.on(RoomEvent.TrackSubscribed, onTrackSubscribed)
  r.on(RoomEvent.TrackUnsubscribed, onTrackUnsubscribed)
  r.on(RoomEvent.ActiveSpeakersChanged, onActiveSpeakers)
  r.on(RoomEvent.Disconnected, () => {
    if (room.value !== r) return
    cleanup(false)
    state.value = 'idle'
  })
  r.on(RoomEvent.TranscriptionReceived, (segments) => {
    const text = segments.map((s) => s.text).filter(Boolean).join(' ').trim()
    if (text) lastHeard.value = text
  })

  // Campus/venue Wi-Fi often blocks UDP & TCP 7881; TURN/TLS over port 443 works reliably.
  const opts = relayOnly
    ? { rtcConfig: { iceTransportPolicy: 'relay' as const }, peerConnectionTimeout: 14000 }
    : { peerConnectionTimeout: 10000 }

  await withTimeout(r.connect(creds.url, creds.token, opts), 15000, 'WebRTC connect timed out')
  await r.startAudio().catch(() => {})
  return r
}

async function connect() {
  if (state.value === 'connecting' || state.value === 'live') return
  state.value = 'connecting'
  error.value = ''
  lastHeard.value = ''

  // Firefox / Zen Browser restricts WebRTC ICE gathering until getUserMedia is granted first.
  let micGranted = false
  if (navigator.mediaDevices?.getUserMedia) {
    phase.value = 'Allow mic…'
    try {
      const stream = await withTimeout(
        navigator.mediaDevices.getUserMedia({ audio: true }),
        15000,
        'Allow mic in browser bar',
      )
      stream.getTracks().forEach((t) => t.stop())
      micGranted = true
    } catch (micErr) {
      // Continue connecting so user can still hear Mazed even without a mic device.
      error.value = micErr instanceof Error ? micErr.message : 'Mic permission denied'
    }
  }

  // Default to TURN/TLS relay (port 443) so restrictive venue Wi-Fi works immediately; pass ?direct=1 for UDP.
  const useDirectFirst = params.get('direct') === '1'
  let r: Room
  try {
    r = await openRoom(!useDirectFirst)
  } catch (firstErr) {
    cleanup(false)
    try {
      r = await openRoom(useDirectFirst)
    } catch (secondErr) {
      cleanup(false)
      error.value = secondErr instanceof Error ? secondErr.message : String(secondErr)
      state.value = 'error'
      return
    }
  }

  muted.value = !micGranted
  state.value = 'live'
  phase.value = ''

  if (micGranted) {
    try {
      await r.localParticipant.setMicrophoneEnabled(true)
      error.value = ''
    } catch (micErr) {
      muted.value = true
      error.value = micErr instanceof Error ? micErr.message : 'Mic unavailable'
    }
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
  phase.value = ''
  if (resetState) state.value = 'idle'
}

async function toggleMute() {
  const r = room.value
  if (!r || state.value !== 'live') return
  const next = !muted.value
  error.value = ''
  try {
    await r.localParticipant.setMicrophoneEnabled(!next)
    muted.value = next
  } catch (e) {
    error.value = e instanceof Error ? e.message : String(e)
  }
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
    <span v-if="error" class="note err" :title="error">{{ error }}</span>
    <span v-else-if="state === 'live' && lastHeard" class="note" :title="lastHeard">“{{ lastHeard }}”</span>
    <button
      v-if="state === 'live'"
      type="button"
      class="btn icon ghost"
      :aria-label="muted ? 'Unmute' : 'Mute'"
      :aria-pressed="muted"
      :title="muted ? 'Unmute' : 'Mute'"
      @click="toggleMute"
    >
      <ServiceGlyph service="mic" />
      <span v-if="muted" class="slash" aria-hidden="true" />
    </button>
    <button
      type="button"
      class="btn voice-btn"
      :class="{ live: state === 'live' }"
      :disabled="state === 'connecting'"
      :title="error || 'Talk to Grok by voice'"
      @click="onPrimary"
    >
      <span v-if="state === 'live' || state === 'connecting'" class="pulse" aria-hidden="true" />
      <ServiceGlyph v-else service="mic" />
      <span>{{ label }}</span>
    </button>
  </div>
</template>

<style scoped>
.voice {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.4rem;
  min-width: 0;
  max-width: 28rem;
}
.voice-btn {
  position: relative;
  flex: none;
}
.voice-btn.live {
  color: var(--on-primary);
  background: var(--primary);
  border-color: var(--primary);
}
.voice-btn.live:hover:not(:disabled) {
  background: var(--primary-hover);
}
.ghost {
  position: relative;
}
.slash {
  position: absolute;
  width: 1.25rem;
  height: 1.5px;
  background: currentColor;
  transform: rotate(-45deg);
}
.pulse {
  width: 0.5rem;
  height: 0.5rem;
  border-radius: 50%;
  background: currentColor;
  flex: none;
}
.voice.connecting .pulse {
  background: var(--amber);
  animation: blink 1s ease-in-out infinite;
}
.voice.live .pulse {
  background: var(--green-bg);
}
.voice.live.speaking .pulse {
  animation: speak 0.85s ease-in-out infinite;
}
.voice.live.muted .pulse {
  background: var(--amber-bg);
  animation: none;
}
.voice.error .voice-btn {
  color: var(--red);
  border-color: var(--red);
}
.note {
  font-size: 0.8125rem;
  color: var(--text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 14rem;
}
.err {
  color: var(--red);
}
@keyframes blink {
  50% {
    opacity: 0.3;
  }
}
@keyframes speak {
  0%,
  100% {
    transform: scale(1);
    opacity: 1;
  }
  50% {
    transform: scale(1.5);
    opacity: 0.7;
  }
}
</style>
