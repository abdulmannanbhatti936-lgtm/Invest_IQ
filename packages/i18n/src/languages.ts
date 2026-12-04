export const SUPPORTED_LANGUAGES = ['en', 'ur'] as const;
export type SupportedLanguage = (typeof SUPPORTED_LANGUAGES)[number];

/** Urdu is written right-to-left (Design.md §23). */
export const isRTL = (language: string): boolean => language.startsWith('ur');

export const I18N_OPTIONS = {
  lng: 'en',
  fallbackLng: 'en',
  supportedLngs: [...SUPPORTED_LANGUAGES],
  interpolation: { escapeValue: false }, // React already escapes
};
