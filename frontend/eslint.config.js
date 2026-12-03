import js from '@eslint/js';
import globals from 'globals';
import reactHooks from 'eslint-plugin-react-hooks';
import tseslint from 'typescript-eslint';

export default tseslint.config(
  { ignores: ['dist', 'android', 'node_modules'] },
  {
    files: ['**/*.{ts,tsx}'],
    extends: [js.configs.recommended, ...tseslint.configs.recommended],
    languageOptions: { ecmaVersion: 2022, globals: globals.browser },
    plugins: { 'react-hooks': reactHooks },
    rules: {
      ...reactHooks.configs.recommended.rules,
      // Browser Speech/WebView APIs have no types; allowed for now.
      '@typescript-eslint/no-explicit-any': 'off',
      // Fetch-on-mount effects (Profile, WeatherView, DiseaseCheck progress) are flagged by this
      // React Compiler rule; tracked as a warning until those pages move to a data hook.
      'react-hooks/set-state-in-effect': 'warn',
    },
  },
);
