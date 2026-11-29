
interface SpeechWindow extends Window {
  speechSynthesis: SpeechSynthesis
}

export function useSpeechSynthesis() {
  const speak = (text: string, language: string) => {
    const speech = (window as SpeechWindow).speechSynthesis

    if (!speech || !text.trim()) return

    speech.cancel()

    const utterance = new SpeechSynthesisUtterance(text)

    utterance.lang = language
    utterance.volume = 1.0
    utterance.rate = 0.9
    utterance.pitch = 1.0

    speech.speak(utterance)
  }

  const stopSpeaking = () => {
    window.speechSynthesis.cancel()
  }

  return { speak, stopSpeaking }
}
