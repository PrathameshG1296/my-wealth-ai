import { LanguageCode } from "./i18n";

const SPEECH_LANG: Record<LanguageCode, string> = {
  hi: "hi-IN",
  mr: "mr-IN",
  en: "en-IN",
};

export function isVoiceRecognitionSupported(): boolean {
  if (typeof window === "undefined") return false;
  return Boolean((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition);
}

export function startVoiceInput(
  lang: LanguageCode,
  onResult: (transcript: string) => void,
  onError: (msg: string) => void
): () => void {
  if (typeof window === "undefined") return () => {};
  const Rec = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  if (!Rec) {
    onError("Voice recognition is not supported in this browser.");
    return () => {};
  }
  const recognition = new Rec();
  recognition.lang = SPEECH_LANG[lang] || "hi-IN";
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  recognition.onresult = (event: any) => {
    const transcript = event?.results?.[0]?.[0]?.transcript || "";
    if (transcript) onResult(transcript);
  };
  recognition.onerror = (event: any) => {
    onError(event?.error || "Voice capture failed");
  };
  recognition.start();
  return () => {
    try {
      recognition.stop();
    } catch {
      // ignore
    }
  };
}

export function speakText(text: string, lang: LanguageCode): boolean {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return false;
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = SPEECH_LANG[lang] || "hi-IN";
  utter.rate = 0.96;
  window.speechSynthesis.speak(utter);
  return true;
}

export function stopSpeaking(): void {
  if (typeof window !== "undefined" && "speechSynthesis" in window) {
    window.speechSynthesis.cancel();
  }
}
