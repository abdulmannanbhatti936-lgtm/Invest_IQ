import i18n, {
  isRTL,
  loadLanguage,
  SUPPORTED_LANGUAGES,
  type SupportedLanguage,
} from '@investiq/i18n';

const KEY = 'investiq.language';

const applyToDocument = (language: string) => {
  document.documentElement.lang = language;
  document.documentElement.dir = isRTL(language) ? 'rtl' : 'ltr';
};

/** Urdu's strings arrive as their own chunk; the switch happens once they are in. */
export const setLanguage = (language: SupportedLanguage) => {
  void loadLanguage(language).then(() => i18n.changeLanguage(language));
  try {
    localStorage.setItem(KEY, language);
  } catch {
    // ignore: preference just won't persist
  }
};

/**
 * Restore the saved language and keep <html dir/lang> in sync with i18n. Resolves once the
 * saved language's strings are loaded, so the first render is already in that language; if
 * they cannot be fetched the app starts in English.
 */
export const initLanguage = async (): Promise<void> => {
  let saved: string | null = null;
  try {
    saved = localStorage.getItem(KEY);
  } catch {
    saved = null;
  }
  i18n.on('languageChanged', applyToDocument);
  if (saved && (SUPPORTED_LANGUAGES as readonly string[]).includes(saved)) {
    try {
      await loadLanguage(saved as SupportedLanguage);
      await i18n.changeLanguage(saved);
    } catch {
      // Offline or the chunk failed: English is bundled, so the app still starts
    }
  }
  applyToDocument(i18n.language);
};
