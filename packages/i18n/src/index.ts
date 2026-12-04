import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import en from './locales/en.json';
import ur from './locales/ur.json';
import { I18N_OPTIONS, type SupportedLanguage } from './languages';

export { SUPPORTED_LANGUAGES, isRTL, type SupportedLanguage } from './languages';

export const resources = {
  en: { translation: en },
  ur: { translation: ur },
} as const;

if (!i18n.isInitialized) {
  void i18n.use(initReactI18next).init({ ...I18N_OPTIONS, resources });
}

/**
 * Both languages are bundled here (mobile); the web build uses `web.ts`, which loads Urdu on
 * demand. Callers await this before switching, whichever entry they get.
 */
export const loadLanguage: (language: SupportedLanguage) => Promise<void> = async () => {};

export { useTranslation, Trans } from 'react-i18next';
export default i18n;
