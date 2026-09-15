import { useState, useRef, useCallback } from 'react'
import toast from 'react-hot-toast'
let globalAudioStream: MediaStream | null = null;

export const useAudioRecorder = () => {
  const [isRecording, setIsRecording] = useState(false)
  const mediaRecorder = useRef<MediaRecorder | null>(null)
  const audioChunks = useRef<Blob[]>([])

  const startRecording = useCallback(async () => {
    try {
      if (!globalAudioStream) {
        globalAudioStream = await navigator.mediaDevices.getUserMedia({
          audio: {
            // Шумопридушення — прибирає фонові звуки (вентилятор, вулиця)
            noiseSuppression: true,
            // Ехоподавлення — прибирає відлуння від динаміків
            echoCancellation: true,
            // Авто-підсилення — підтягує тихий голос автоматично
            autoGainControl: true,
            // Пріоритет — голос, не музика
            channelCount: 1,
            sampleRate: 16000,
          }
        })
      }
      const stream = globalAudioStream;
      
      // На iOS Safari бувають проблеми з webm, можна спробувати mp4
      let mimeType = 'audio/webm'
      if (!MediaRecorder.isTypeSupported(mimeType)) {
        mimeType = 'audio/mp4' // fallback for Safari
      }
      
      mediaRecorder.current = new MediaRecorder(stream, { mimeType })
      audioChunks.current = []

      mediaRecorder.current.ondataavailable = (e) => {
        if (e.data.size > 0) {
          audioChunks.current.push(e.data)
        }
      }

      mediaRecorder.current.start()
      setIsRecording(true)
    } catch (err) {
      console.error('Error accessing microphone:', err)
      toast.error('Немає доступу до мікрофона')
    }
  }, [])

  const stopRecording = useCallback((): Promise<Blob | null> => {
    return new Promise((resolve) => {
      if (!mediaRecorder.current || mediaRecorder.current.state === 'inactive') {
        resolve(null)
        return
      }

      mediaRecorder.current.onstop = () => {
        const audioBlob = new Blob(audioChunks.current, { type: mediaRecorder.current?.mimeType || 'audio/webm' })
        audioChunks.current = []
        setIsRecording(false)
        // We intentionally don't stop the tracks here to avoid repeatedly 
        // asking for microphone permissions on some mobile browsers.
        // mediaRecorder.current?.stream.getTracks().forEach((track) => track.stop())
        resolve(audioBlob)
      }

      mediaRecorder.current.stop()
    })
  }, [])

  return {
    isRecording,
    startRecording,
    stopRecording,
  }
}
