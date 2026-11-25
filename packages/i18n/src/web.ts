import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import en from './locales/en.json';
import { I18N_OPTIONS, type SupportedLanguage } from './languages';

export { SUPPORTED_LANGUAGES, isRTL, type SupportedLanguage } from './languages';

/**
 * The web entry (aliased in apps/web/vite.config.ts): English ships with the app, Urdu is a
 * separate chunk fetched the first time it is chosen, so English visitors never download it
 * (about 17 KB gzip off the first load; phone LCP, Memory.md §4).
 */
const LOADERS: Record<Exclude<SupportedLanguage, 'en'>, () => Promise<{ default: object }>> = {
  ur: () => import('./locales/ur.json'),
};

export const resources = { en: { translation: en } } as const;

if (!i18n.isInitialized) {
  void i18n.use(initReactI18next).init({ ...I18N_OPTIONS, resources });
}

export const loadLanguage = async (language: SupportedLanguage): Promise<void> => {
  if (language === 'en' || i18n.hasResourceBundle(language, 'translation')) return;
  const { default: messages } = await LOADERS[language]();
  i18n.addResourceBundle(language, 'translation', messages, true, true);
};

export { useTranslation, Trans } from 'react-i18next';
export default i18n;
