import { useCallback, useEffect, useRef, useState } from 'react'
import { watchVoice } from './voiceMeter'
import toast from 'react-hot-toast'
import { isDesignPreview } from '@/api/client'

const AUDIO_TYPES = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/webm', 'audio/ogg;codecs=opus']

function release(stream: MediaStream | null) {
  stream?.getTracks().forEach((track) => track.stop())
}

export const useAudioRecorder = (meter?: { readonly current: HTMLElement | null }) => {
  const livePreview = isDesignPreview && !!meter && new URLSearchParams(location.search).get('mic') === 'live'
  const meterCleanup = useRef<(() => void) | null>(null)
  const previewStream = useRef<MediaStream | null>(null)
  const clearMeter = useCallback(() => {
    meterCleanup.current?.()
    meterCleanup.current = null
    release(previewStream.current)
    previewStream.current = null
  }, [])
  const [isRecording, setIsRecording] = useState(false)
  const [isRequesting, setIsRequesting] = useState(false)
  const recorder = useRef<MediaRecorder | null>(null)
  const previewRecording = useRef(false)
  const requesting = useRef(false)
  const mounted = useRef(false)
  const finished = useRef<Promise<Blob | null> | null>(null)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      clearMeter()
      previewRecording.current = false
      if (recorder.current?.state === 'recording') recorder.current.stop()
      release(recorder.current?.stream ?? null)
    }
  }, [clearMeter])

  const startRecording = useCallback(async () => {
    if (isDesignPreview && !livePreview) {
      previewRecording.current = true
      setIsRecording(true)
      return
    }
    if (requesting.current || recorder.current || previewStream.current) return
    if (!navigator.mediaDevices?.getUserMedia || (!livePreview && typeof MediaRecorder === 'undefined')) {
      toast.error('Тут мікрофон недоступний. Надішли голосове в чаті Remy у Telegram.')
      return
    }

    requesting.current = true
    setIsRequesting(true)
    let stream: MediaStream | null = null
    let permissionTimeout: number | undefined
    let timedOut = false
    try {
      const microphone = navigator.mediaDevices.getUserMedia({
        audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
      })
      stream = await Promise.race([
        microphone.then((result) => {
          if (timedOut) release(result)
          return result
        }),
        new Promise<never>((_, reject) => {
          permissionTimeout = window.setTimeout(() => {
            timedOut = true
            reject(new DOMException('Microphone request timed out', 'TimeoutError'))
          }, 15000)
        }),
      ])
      if (!mounted.current || document.hidden) {
        release(stream)
        return
      }

      if (meter?.current) meterCleanup.current = watchVoice(stream, meter.current)
      if (livePreview) {
        if (!meterCleanup.current) {
          release(stream)
          toast.error('Вимірювання гучності недоступне у цьому браузері.')
          return
        }
        previewStream.current = stream
        previewRecording.current = true
        stream.getAudioTracks()[0]?.addEventListener('ended', () => {
          if (previewStream.current !== stream) return
          clearMeter()
          previewRecording.current = false
          setIsRecording(false)
        }, { once: true })
        setIsRecording(true)
        return
      }

      const mimeType = AUDIO_TYPES.find((type) => MediaRecorder.isTypeSupported?.(type))
      const current = new MediaRecorder(stream, mimeType ? { mimeType } : undefined)
      const chunks: Blob[] = []
      const reset = () => {
        clearMeter()
        release(current.stream)
        if (recorder.current === current) recorder.current = null
        if (mounted.current) setIsRecording(false)
      }

      current.ondataavailable = ({ data }) => {
        if (data.size > 0) chunks.push(data)
      }
      finished.current = new Promise((resolve) => {
        current.onstop = () => {
          reset()
          resolve(chunks.length ? new Blob(chunks, { type: chunks[0].type || current.mimeType }) : null)
        }
        current.onerror = () => {
          current.onstop = null
          reset()
          if (mounted.current) toast.error('Запис перервався. Спробуй ще раз.')
          resolve(null)
        }
      })

      current.start()
      recorder.current = current
      setIsRecording(true)
    } catch (error) {
      clearMeter()
      release(stream)
      if (mounted.current) {
        const name = error instanceof DOMException ? error.name : ''
        if (name === 'NotAllowedError' || name === 'SecurityError') {
          toast.error('У налаштуваннях телефона відкрий Telegram → Дозволи → Мікрофон. Дозволь запис і знову відкрий Remy.', { duration: 7000 })
        } else if (name === 'TimeoutError') {
          toast.error('Доступ до мікрофона не підтверджено. Спробуй ще раз або надішли голосове в чаті Remy.')
        } else if (name === 'NotFoundError') {
          toast.error('Мікрофон не знайдено. Перевір підключення або надішли голосове в чаті Remy.')
        } else {
          toast.error('Не вдалося почати запис. Спробуй ще раз.')
        }
      }
    } finally {
      window.clearTimeout(permissionTimeout)
      requesting.current = false
      if (mounted.current) setIsRequesting(false)
    }
  }, [meter, livePreview, clearMeter])

  useEffect(() => {
    function stopWhenHidden() {
      if (!document.hidden || recorder.current?.state !== 'recording') return
      recorder.current.stop()
      toast('Запис зупинено без надсилання.')
    }
    document.addEventListener('visibilitychange', stopWhenHidden)
    return () => document.removeEventListener('visibilitychange', stopWhenHidden)
  }, [])

  const stopRecording = useCallback(async () => {
    if (isDesignPreview) {
      if (!previewRecording.current) return null
      previewRecording.current = false
      clearMeter()
      setIsRecording(false)
      return new Blob(['design preview'], { type: 'audio/webm' })
    }
    const current = recorder.current
    if (!current || current.state === 'inactive') return null
    current.stop()
    const blob = await finished.current
    if (mounted.current && !blob) toast.error('Запис порожній. Спробуй записати ще раз.')
    return blob
  }, [clearMeter])

  return { isRecording, isRequesting, startRecording, stopRecording }
}
