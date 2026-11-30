export function useSpeechSynthesis() {
  const speak = (text: string, language: string): boolean => {
    const speech = window.speechSynthesis

    if (!speech || !text.trim()) return false

    const voices = speech.getVoices()
    const lang = language.toLowerCase()
    const base = lang.split('-')[0]

    const matching = voices.filter(
      voice =>
        voice.lang.toLowerCase().split('-')[0] === base
    )

    const voice =
      matching.find(v => v.localService && v.lang.toLowerCase() === lang) ||
      matching.find(v => v.localService) ||
      matching.find(v => v.lang.toLowerCase() === lang) ||
      matching[0]

    if (!voice) return false

    speech.cancel()

    const utterance = new SpeechSynthesisUtterance(text)

    utterance.voice = voice
    utterance.lang = voice.lang
    utterance.volume = 1.0
    utterance.rate = 1.0
    utterance.pitch = 1.0

    speech.speak(utterance)

    return true
  }

  const stopSpeaking = () => {
    window.speechSynthesis?.cancel()
  }

  return { speak, stopSpeaking }
}